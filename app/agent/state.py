from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    # input
    session_id: str
    message: str
    lang: str
    platform: str
    market: str
    history: list[dict[str, str]]

    # routing
    intent: str
    confidence: float
    need_clarification: bool
    product_hint: str
    order_id: str
    reason: str

    # retrieval / tools
    source_types: list[str]
    hits: list[Any]
    tool_calls: list[dict[str, Any]]
    citations: list[dict[str, Any]]

    # output
    reply: str
    handoff: bool
    handoff_reason: str
    ticket_id: str
    pending_approval: dict[str, Any] | None
    usage: dict[str, float]
    prompt_version: str