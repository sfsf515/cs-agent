"""Hybrid retriever: cosine (vector) + BM25, weighted by settings.bm25_weight."""

import re
from functools import lru_cache

import jieba
import numpy as np
from rank_bm25 import BM25Okapi

from app.core.config import get_settings
from app.core.lang import EN, ZH
from app.rag.embedder import Embedder
from app.rag.store import BaseVectorStore, LocalVectorStore, default_store_path
from app.schemas.kb import KBChunk, KBHit

_ALNUM_OR_CJK = re.compile(r"[0-9A-Za-z一-鿿]")
_CJK = re.compile(r"[一-鿿]")
_EN_WORD = re.compile(r"[a-z0-9][a-z0-9'\-]*")

_TOKEN_CACHE_LIMIT = 5000

_STOPWORDS = frozenset(
    """
    the a an and or of to in on at for with by is are was were be been being
    do does did have has had i you he she it we they this that these those my
    your our their me us them as from what which who how when where why can
    could should would will shall may might must not no yes if then than so
    such about into over under out up down there here
    的 了 吗 呢 吧 啊 呀 哦 嗯 是 在 有 我 你 您 他 她 它 我们 你们 他们
    这 那 这个 那个 就 都 也 还 和 与 及 或 而 但 如果 因为 所以 可以 请
    问 一下 怎么 什么 为什么 哪个 是否 一个 要 会 能 把 被 给 对 从 到 上
    下 中 里 后 前 时候 的时候
    """.split()
)


def _clean(tokens: list[str]) -> list[str]:
    return [
        token
        for token in tokens
        if token and token not in _STOPWORDS and _ALNUM_OR_CJK.search(token)
    ]


def _tokenize_zh(text: str) -> list[str]:
    return _clean([word.strip().lower() for word in jieba.lcut(text)])


def _tokenize_en(text: str) -> list[str]:
    return _clean(_EN_WORD.findall(text.lower()))


def tokenize(text: str, lang: str) -> list[str]:
    return _tokenize_en(text) if lang == EN else _tokenize_zh(text)


def _pick_lang(text: str) -> str:
    return ZH if _CJK.search(text) else EN


class Retriever:
    min_score = 0.05
    semantic_floor = 0.5

    def __init__(
        self,
        store: BaseVectorStore | None = None,
        embedder: Embedder | None = None,
    ) -> None:
        self.store = store if store is not None else LocalVectorStore(default_store_path())
        self.embedder = embedder if embedder is not None else Embedder()
        self.bm25_weight = float(get_settings().bm25_weight)
        self._token_cache: dict[str, list[str]] = {}

    def _chunk_tokens(self, chunk: KBChunk) -> list[str]:
        cached = self._token_cache.get(chunk.text)
        if cached is None:
            cached = tokenize(chunk.text, _pick_lang(chunk.text))
            if len(self._token_cache) >= _TOKEN_CACHE_LIMIT:
                self._token_cache.clear()
            self._token_cache[chunk.text] = cached
        return cached

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        types: list[str] | None = None,
        platform: str | None = None,
        market: str | None = None,
        lang: str | None = None,
    ) -> list[KBHit]:
        text = (query or "").strip()
        if not text or top_k <= 0:
            return []
        chunks = self.store.list_chunks(
            types=types, platform=platform, market=market, lang=lang
        )
        if not chunks:
            return []

        vector_scores = dict(
            (chunk.chunk_id, score)
            for chunk, score in self.store.score_all(
                self.embedder.embed_query(text),
                types=types,
                platform=platform,
                market=market,
                lang=lang,
            )
        )

        query_tokens = tokenize(text, _pick_lang(text))
        bm25 = np.zeros(len(chunks), dtype=np.float32)
        corpus = [self._chunk_tokens(chunk) for chunk in chunks]
        if query_tokens and any(corpus):
            bm25 = np.maximum(
                np.asarray(BM25Okapi(corpus).get_scores(query_tokens), dtype=np.float32),
                0.0,
            )
        bm25_max = float(bm25.max()) if bm25.size else 0.0

        weight = min(1.0, max(0.0, self.bm25_weight))
        hits: list[KBHit] = []
        for idx, chunk in enumerate(chunks):
            vector_score = max(0.0, float(vector_scores.get(chunk.chunk_id, 0.0)))
            bm25_score = float(bm25[idx]) / bm25_max if bm25_max > 0 else 0.0
            bm25_score = min(1.0, max(0.0, bm25_score))
            score = (1.0 - weight) * vector_score + weight * bm25_score
            if score < self.min_score:
                continue
            if bm25_score <= 0 and vector_score < self.semantic_floor:
                continue
            if vector_score > 0 and bm25_score > 0:
                source = "hybrid"
            elif vector_score > 0:
                source = "vector"
            else:
                source = "bm25"
            hits.append(KBHit(chunk=chunk, score=round(score, 4), source=source))

        hits.sort(key=lambda hit: (-hit.score, hit.chunk.chunk_id))
        seen: set[tuple[str, str]] = set()
        unique: list[KBHit] = []
        for hit in hits:
            key = (hit.chunk.doc_id, hit.chunk.text)
            if key in seen:
                continue
            seen.add(key)
            unique.append(hit)
            if len(unique) >= top_k:
                break
        return unique


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever()