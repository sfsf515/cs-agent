from typing import Any, Literal

from pydantic import BaseModel, Field

Lang = Literal["zh", "en"]
Platform = Literal["amazon", "tiktok", "walmart", "internal"]
Market = Literal["US", "UK", "DE", "FR", "ES", "JP", "NA"]

PRE_SALE_INTENTS = (
    "restock_availability",
    "price_link",
    "material",
    "size_fit",
    "styling",
    "shipping",
    "after_sales",
    "banter_support",
    "product_lookup_ambiguous",
)

AFTER_SALE_INTENTS = (
    "refund_return",
    "logistics_issue",
    "product_defect",
    "compensation",
    "order_payment",
    "complaint",
)

ALL_INTENTS = PRE_SALE_INTENTS + AFTER_SALE_INTENTS


class ChatRequest(BaseModel):
    session_id: str
    message: str
    lang: Lang | None = None
    platform: Platform = "amazon"
    market: Market = "US"
    user_id: str | None = None


class Citation(BaseModel):
    doc_id: str
    title: str
    source_type: Literal["product", "policy", "faq", "ticket"]
    source_url: str | None = None
    section: str = ""
    snippet: str = ""


class RetrievedChunk(BaseModel):
    """What the retriever returned this turn. Used by the eval harness."""

    doc_id: str
    title: str = ""
    section: str = ""
    score: float = 0.0
    source_type: str = "policy"


class ToolCallRecord(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result_summary: str = ""
    ok: bool = True
    latency_ms: int = 0
    requires_approval: bool = False


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_cny: float = 0.0


class PendingApproval(BaseModel):
    session_id: str
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    reason: str = ""


class ResumeRequest(BaseModel):
    session_id: str
    approved: bool
    note: str = ""


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    lang: Lang
    intent: str
    citations: list[Citation] = Field(default_factory=list)
    retrieved: list[RetrievedChunk] = Field(default_factory=list)
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    needs_clarification: bool = False
    handoff: bool = False
    handoff_reason: str | None = None
    ticket_id: str | None = None
    pending_approval: PendingApproval | None = None
    usage: Usage = Field(default_factory=Usage)
    latency_ms: int = 0
    prompt_version: str = "v1"