"""Embeddings: Bailian text-embedding-v3 (OpenAI-compatible) with an offline
deterministic hash fallback when no API key is configured."""

import hashlib
import logging
import os
import re
import time

import httpx
import numpy as np

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_CJK_RUN = re.compile(r"[一-鿿]+")
_WORD = re.compile(r"[a-z0-9][a-z0-9'\-]*")


class Embedder:
    batch_size = 10

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str | None = None,
        model: str | None = None,
        dim: int | None = None,
        timeout_s: float | None = None,
        max_retries: int = 3,
    ) -> None:
        settings = get_settings()
        if api_key is None:
            api_key = settings.dashscope_api_key or os.environ.get("DASHSCOPE_API_KEY", "")
        self.api_key = (api_key or "").strip()
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.model = model or settings.embed_model
        self.dim = int(dim or settings.embed_dim)
        self.timeout_s = float(timeout_s or settings.llm_timeout_s)
        self.max_retries = max(1, int(max_retries))
        if self.degraded:
            logger.warning(
                "DASHSCOPE_API_KEY not set; using deterministic hash embeddings (dim=%d)",
                self.dim,
            )

    @property
    def degraded(self) -> bool:
        return not self.api_key

    @property
    def name(self) -> str:
        return "hash" if self.degraded else self.model

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_documents([text])[0]

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        items = list(texts)
        if not items:
            return np.zeros((0, self.dim), dtype=np.float32)
        if self.degraded:
            return np.stack([self._hash_embed(t) for t in items]).astype(np.float32)
        rows: list[list[float]] = []
        for start in range(0, len(items), self.batch_size):
            rows.extend(self._embed_batch(items[start:start + self.batch_size]))
        matrix = np.asarray(rows, dtype=np.float32)
        if matrix.ndim != 2 or matrix.shape[1] != self.dim:
            raise RuntimeError(
                f"embedding dim mismatch: expected {self.dim}, got {matrix.shape[1:]}"
            )
        return matrix

    def _embed_batch(self, batch: list[str]) -> list[list[float]]:
        payload = {
            "model": self.model,
            "input": [text if text.strip() else " " for text in batch],
            "dimensions": self.dim,
            "encoding_format": "float",
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        url = f"{self.base_url}/embeddings"
        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                with httpx.Client(timeout=self.timeout_s) as client:
                    resp = client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json().get("data") or []
                if len(data) != len(batch):
                    raise ValueError(f"expected {len(batch)} embeddings, got {len(data)}")
                data = sorted(data, key=lambda row: row.get("index", 0))
                return [[float(x) for x in row["embedding"]] for row in data]
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                last_error = exc
                if attempt + 1 < self.max_retries:
                    time.sleep(0.5 * (2 ** attempt))
        raise RuntimeError(
            f"embedding request failed after {self.max_retries} attempts: {last_error}"
        ) from last_error

    def _hash_embed(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        lowered = (text or "").lower()
        weighted: list[tuple[str, float]] = []
        for run in _CJK_RUN.findall(lowered):
            weighted.extend((ch, 0.5) for ch in run)
            weighted.extend((run[i:i + 2], 1.0) for i in range(len(run) - 1))
        weighted.extend((word, 1.0) for word in _WORD.findall(lowered))
        if not weighted:
            return vec
        for token, weight in weighted:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if digest[4] & 1 else -1.0
            vec[idx] += sign * weight
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec