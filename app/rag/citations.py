"""KBHit -> Citation conversion, deduplicated by document."""

import re

from app.schemas.chat import Citation
from app.schemas.kb import KBHit

_WS_RE = re.compile(r"\s+")
_SENTENCE_ENDS = ("。", "！", "？", ". ", "! ", "? ")


def _chunk_body(hit: KBHit) -> str:
    text = hit.chunk.text
    section = hit.chunk.section.strip()
    if section and text.startswith(section):
        text = text[len(section):].lstrip(" \n#-")
    return text or hit.chunk.text


def snippet(text: str, max_len: int = 220) -> str:
    flat = _WS_RE.sub(" ", text or "").strip()
    if len(flat) <= max_len:
        return flat
    cut = flat[:max_len]
    best = max(cut.rfind(mark) for mark in _SENTENCE_ENDS)
    if best >= max_len // 2:
        cut = cut[: best + 1]
    return cut.rstrip() + "…"


def build_citations(
    hits: list[KBHit], *, max_snippet: int = 220, max_items: int | None = None
) -> list[Citation]:
    out: list[Citation] = []
    seen: set[str] = set()
    for hit in hits:
        chunk = hit.chunk
        if chunk.doc_id in seen:
            continue
        seen.add(chunk.doc_id)
        out.append(
            Citation(
                doc_id=chunk.doc_id,
                title=chunk.title,
                source_type=chunk.type,
                source_url=chunk.source_url,
                section=chunk.section,
                snippet=snippet(_chunk_body(hit), max_snippet),
            )
        )
        if max_items is not None and len(out) >= max_items:
            break
    return out