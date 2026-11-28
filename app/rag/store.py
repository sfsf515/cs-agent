"""Local vector store (numpy + sqlite) with a pluggable base class.

To switch to Qdrant later, implement ``BaseVectorStore`` with a ``QdrantClient``:
``upsert_doc`` maps to ``client.upsert(collection, points=[PointStruct(id=chunk_id,
vector=vec, payload={...metadata, "text": text})])``, ``score_all`` maps to
``client.query_points(..., query_filter=Filter(must=[FieldCondition(key="lang",
match=MatchValue(value=lang)), ...]))``, and ``list_chunks`` maps to ``scroll``.
The sqlite columns below (type/platform/market/lang/doc_id) are the payload keys.
"""

import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import numpy as np

from app.core.config import get_settings
from app.schemas.kb import KBChunk

_META_COLUMNS = (
    "chunk_id, doc_id, type, platform, market, lang, title, section, "
    "text, source_url, effective_date, version"
)


def default_store_path() -> Path:
    return Path(get_settings().data_dir) / "kb.sqlite3"


class BaseVectorStore(ABC):
    @abstractmethod
    def upsert_doc(self, doc_id: str, chunks: list[KBChunk], vectors: np.ndarray) -> None: ...

    @abstractmethod
    def delete_doc(self, doc_id: str) -> int: ...

    @abstractmethod
    def list_chunks(
        self,
        *,
        types: list[str] | None = None,
        platform: str | None = None,
        market: str | None = None,
        lang: str | None = None,
    ) -> list[KBChunk]: ...

    @abstractmethod
    def score_all(
        self,
        vector: np.ndarray,
        *,
        types: list[str] | None = None,
        platform: str | None = None,
        market: str | None = None,
        lang: str | None = None,
    ) -> list[tuple[KBChunk, float]]: ...

    @abstractmethod
    def count(self) -> int: ...

    @abstractmethod
    def clear(self) -> None: ...

    def search(
        self,
        vector: np.ndarray,
        *,
        top_k: int = 10,
        types: list[str] | None = None,
        platform: str | None = None,
        market: str | None = None,
        lang: str | None = None,
    ) -> list[tuple[KBChunk, float]]:
        return self.score_all(
            vector, types=types, platform=platform, market=market, lang=lang
        )[: max(0, top_k)]


def _where(
    types: list[str] | None,
    platform: str | None,
    market: str | None,
    lang: str | None,
) -> tuple[str, list[str]]:
    clauses: list[str] = []
    params: list[str] = []
    if types:
        clauses.append(f"type IN ({','.join('?' for _ in types)})")
        params.extend(types)
    for column, value in (("platform", platform), ("market", market), ("lang", lang)):
        if value:
            clauses.append(f"{column} = ?")
            params.append(value)
    return (" WHERE " + " AND ".join(clauses) if clauses else "", params)


class LocalVectorStore(BaseVectorStore):
    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_store_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=15000")
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _ensure_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chunk_id TEXT NOT NULL UNIQUE,
                    doc_id TEXT NOT NULL,
                    type TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    market TEXT NOT NULL,
                    lang TEXT NOT NULL,
                    title TEXT NOT NULL,
                    section TEXT NOT NULL DEFAULT '',
                    text TEXT NOT NULL,
                    source_url TEXT,
                    effective_date TEXT,
                    version TEXT NOT NULL DEFAULT '',
                    dim INTEGER NOT NULL,
                    vector BLOB NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
                CREATE INDEX IF NOT EXISTS idx_chunks_type ON chunks(type);
                """
            )

    def upsert_doc(self, doc_id: str, chunks: list[KBChunk], vectors: np.ndarray) -> None:
        matrix = np.asarray(vectors, dtype=np.float32)
        if matrix.ndim != 2 or matrix.shape[0] != len(chunks):
            raise ValueError("vectors must be a 2-D array aligned with chunks")
        rows = [
            (
                chunk.chunk_id,
                chunk.doc_id,
                chunk.type,
                chunk.platform,
                chunk.market,
                chunk.lang,
                chunk.title,
                chunk.section,
                chunk.text,
                chunk.source_url,
                chunk.effective_date,
                chunk.version,
                int(matrix.shape[1]),
                matrix[i].tobytes(),
            )
            for i, chunk in enumerate(chunks)
        ]
        with self._conn() as conn:
            conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            conn.executemany(
                """
                INSERT INTO chunks (
                    chunk_id, doc_id, type, platform, market, lang, title,
                    section, text, source_url, effective_date, version, dim, vector
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def delete_doc(self, doc_id: str) -> int:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
            return cur.rowcount

    def list_chunks(
        self,
        *,
        types: list[str] | None = None,
        platform: str | None = None,
        market: str | None = None,
        lang: str | None = None,
    ) -> list[KBChunk]:
        where, params = _where(types, platform, market, lang)
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT {_META_COLUMNS} FROM chunks{where} ORDER BY id", params
            ).fetchall()
        return [self._row_to_chunk(row) for row in rows]

    def score_all(
        self,
        vector: np.ndarray,
        *,
        types: list[str] | None = None,
        platform: str | None = None,
        market: str | None = None,
        lang: str | None = None,
    ) -> list[tuple[KBChunk, float]]:
        where, params = _where(types, platform, market, lang)
        with self._conn() as conn:
            rows = conn.execute(
                f"SELECT {_META_COLUMNS}, vector FROM chunks{where}", params
            ).fetchall()
        if not rows:
            return []
        query = np.asarray(vector, dtype=np.float32).reshape(-1)
        matrix = np.stack(
            [np.frombuffer(row["vector"], dtype=np.float32) for row in rows]
        )
        if matrix.shape[1] != query.shape[0]:
            raise RuntimeError(
                "embedding dim mismatch between store and query "
                f"({matrix.shape[1]} vs {query.shape[0]}); re-run scripts/ingest_kb.py"
            )
        norms = np.linalg.norm(matrix, axis=1) * float(np.linalg.norm(query))
        sims = np.divide(
            matrix @ query,
            norms,
            out=np.zeros(len(rows), dtype=np.float32),
            where=norms > 0,
        )
        order = np.argsort(-sims)
        return [(self._row_to_chunk(rows[i]), float(sims[i])) for i in order]

    def count(self) -> int:
        with self._conn() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])

    def clear(self) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM chunks")

    @staticmethod
    def _row_to_chunk(row: sqlite3.Row) -> KBChunk:
        return KBChunk(
            chunk_id=row["chunk_id"],
            doc_id=row["doc_id"],
            type=row["type"],
            platform=row["platform"],
            market=row["market"],
            lang=row["lang"],
            title=row["title"],
            section=row["section"],
            text=row["text"],
            source_url=row["source_url"],
            effective_date=row["effective_date"],
            version=row["version"],
        )