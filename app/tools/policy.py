"""Policy retrieval scoped by market and platform."""

from __future__ import annotations

from app.schemas.tools import ToolResult, ToolSpec

TOOLS = [
    ToolSpec(
        name="search_policy",
        description="检索平台政策：退换货、物流时效、运费承担、补偿规则；可按平台/市场过滤",
        params_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "topic": {"type": "string"},
                "platform": {"type": "string"},
                "market": {"type": "string"},
                "limit": {"type": "integer", "default": 5},
            },
            "required": ["query"],
        },
        source_types=["policy"],
    )
]

TOPIC_TERMS = {
    "return": ["return", "refund", "退货", "退款"],
    "shipping": ["shipping", "delivery", "物流", "发货"],
    "compensation": ["compensat", "a-to-z", "补偿", "赔付"],
    "payment": ["payment", "charge", "支付", "扣款"],
}


def search_policy(
    query: str,
    topic: str | None = None,
    platform: str | None = None,
    market: str | None = None,
    limit: int = 5,
) -> ToolResult:
    from app.rag.retriever import get_retriever

    final_query = query
    if topic:
        terms = TOPIC_TERMS.get(topic.lower(), [])
        if terms:
            final_query = f"{query} {' '.join(terms)}"

    hits = get_retriever().search(
        final_query, top_k=limit, types=["policy"], platform=platform or None, market=market or None
    )
    if not hits:
        return ToolResult(ok=True, data={"query": query, "items": [], "note": "no_policy_match"})
    items = [
        {
            "doc_id": h.chunk.doc_id,
            "title": h.chunk.title,
            "section": h.chunk.section,
            "market": h.chunk.market,
            "platform": h.chunk.platform,
            "score": round(h.score, 4),
            "text": h.chunk.text,
        }
        for h in hits
    ]
    return ToolResult(
        ok=True, data={"query": query, "items": items}, citations=[h.chunk.doc_id for h in hits]
    )


HANDLERS = {"search_policy": search_policy}