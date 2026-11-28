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
def _alias_map() -> dict[str, str]:
    path: Path = get_settings().kb_dir / "product" / "alias_map.jsonl"
    mapping: dict[str, str] = {}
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
                mapping[str(alias).lower()] = str(sku)
    return mapping


def expand_query(query: str) -> tuple[str, list[str]]:
    """Append alias hits so '加绒白牛' also matches 'Fleece Lined Jeans'."""
    lowered = (query or "").lower()
    matched = [alias for alias in _alias_map() if alias and alias in lowered]
    if not matched:
        return query, []
    return query + " " + " ".join(matched), matched


def search_product(
    query: str, category: str | None = None, color: str | None = None, limit: int = 5
) -> ToolResult:
    from app.rag.retriever import get_retriever

    expanded, aliases = expand_query(query)
    hits = get_retriever().search(expanded, top_k=limit, types=["product"])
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