from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class EvalCase(BaseModel):
    """Mirrors data/eval/zh_live_queries.jsonl field-for-field."""

    model_config = ConfigDict(extra="ignore")

    id: str
    lang: Literal["zh", "en"]
    source: str
    suite: Literal["product", "policy", "conversation", "clarify"]
    intent: str
    query: str

    raw_query: str = ""
    source_file: str = ""
    source_platform: str = ""
    market: str = "N/A"

    product_hints: list[str] = Field(default_factory=list)
    product_categories: list[str] = Field(default_factory=list)

    expected_behavior: str = ""
    expected_tools: list[str] = Field(default_factory=list)
    expected_source_types: list[str] = Field(default_factory=list)
    expected_points: list[str] = Field(default_factory=list)
    expected_citations: list[str] = Field(default_factory=list)

    should_refuse: bool = False
    should_handoff: bool = False
    needs_clarification: bool = False
    difficulty: Literal["easy", "medium", "hard"] = "easy"
    occurrences: int = 1
    notes: str = ""
    answer_key_status: str = "pending_knowledge_base"


class CaseResult(BaseModel):
    case_id: str
    lang: str
    suite: str
    intent_expected: str
    intent_predicted: str = ""
    behavior_expected: str = ""
    behavior_predicted: str = ""
    tool_hit: bool | None = None
    clarification_ok: bool | None = None
    handoff_ok: bool | None = None
    refusal_ok: bool | None = None
    retrieval_hit_at_5: bool | None = None
    reply: str = ""
    citations: list[str] = Field(default_factory=list)
    answer_score: float | None = None
    citation_score: float | None = None
    judge_reason: str = ""
    judge_status: str = ""
    latency_ms: int = 0
    cost_cny: float = 0.0
    prompt_version: str = ""
    error: str | None = None


class EvalRunRequest(BaseModel):
    suite: Literal["zh", "en", "aftersale", "safety"] = "zh"
    lang: str = ""
    prompt_version: str = "v2"
    limit: int = 0
    tag: str = ""