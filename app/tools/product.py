"""Product search: retrieval plus live-stream nickname resolution."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings
from app.schemas.tools import ToolResult, ToolSpec

TOOLS = [
    ToolSpec(
        name="search_product",
        description="按商品名称、颜色、品类或直播间昵称检索商品，返回价格、库存、材质、尺码",
        params_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "category": {"type": "string"},
                "color": {"type": "string"},
                "limit": {"type": "integer", "default": 5},
            },
            "required": ["query"],
        },
        source_types=["product"],
    )
]


@lru_cache(maxsize=1)
def _alias_map() -> dict[str, tuple[str, float]]:
    path: Path = get_settings().kb_dir / "product" / "alias_map.jsonl"
    mapping: dict[str, tuple[str, float]] = {}
    if not path.exists():
        return mapping
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            alias, sku = row.get("alias"), row.get("sku")
            if alias and sku:
                try:
                    confidence = float(row.get("confidence") or 0.0)
                except (TypeError, ValueError):
                    confidence = 0.0
                mapping[str(alias).lower()] = (str(sku), confidence)
    return mapping


def _match_aliases(query: str) -> list[tuple[str, str, float]]:
    """(alias, sku, confidence) for every alias present in the query."""
    lowered = (query or "").lower()
    matched = []
    for alias, (sku, confidence) in _alias_map().items():
        if alias and alias in lowered:
            matched.append((alias, sku, confidence))
    matched.sort(key=lambda item: (-item[2], -len(item[0])))
    return matched


def expand_query(query: str) -> tuple[str, list[str]]:
    """Append alias hits so '加绒白牛' also matches 'Fleece Lined Jeans'."""
    matched = [alias for alias, _sku, _conf in _match_aliases(query)]
    if not matched:
        return query, []
    return query + " " + " ".join(matched), matched


def search_product(
    query: str, category: str | None = None, color: str | None = None, limit: int = 5
) -> ToolResult:
    from app.rag.retriever import get_retriever

    expanded, aliases = expand_query(query)
    hits = get_retriever().search(expanded, top_k=limit, types=["product"])
    matched_skus = {sku for _alias, sku, _conf in _match_aliases(query)}
    if matched_skus:
        # 别名命中的SKU置顶（按置信度），其余按检索分，
        # 避免"毛毛马甲"被沾边商品（如毛毛外套）盖过
        def _rank(hit) -> tuple:
            sku = hit.chunk.doc_id.removeprefix("product_")
            return (sku not in matched_skus, -hit.score)
        hits = sorted(hits, key=_rank)
    if category:
        hits = [h for h in hits if category in (h.chunk.text + h.chunk.title)]
    if color:
        hits = [h for h in hits if color in (h.chunk.text + h.chunk.title)]
    if not hits:
        return ToolResult(ok=True, data={"query": query, "items": [], "matched_aliases": aliases})
    items = [
        {
            "doc_id": h.chunk.doc_id,
            "title": h.chunk.title,
            "section": h.chunk.section,
            "score": round(h.score, 4),
            "text": h.chunk.text,
        }
        for h in hits
    ]
    return ToolResult(
        ok=True,
        data={"query": query, "items": items, "matched_aliases": aliases},
        citations=[h.chunk.doc_id for h in hits],
    )


HANDLERS = {"search_product": search_product}