"""Run the zh/en eval sets through the agent graph and score them.

Behaviour predictions are derived from what the agent actually did
(tool calls / clarification flag / handoff flag), not guessed from the reply.
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from app.agent.graph import run_turn
from app.core.config import get_settings
from app.schemas.evalcase import CaseResult, EvalCase


def load_cases(path: Path, limit: int | None = None) -> list[EvalCase]:
    cases: list[EvalCase] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            cases.append(EvalCase(**json.loads(line)))
            if limit and len(cases) >= limit:
                break
    return cases


def _behavior_of(response) -> str:
    tools = {call.name for call in response.tool_calls}
    if response.needs_clarification:
        return "ask_clarification"
    if "handoff_human" in tools:
        return "handoff"
    if "search_product" in tools and "search_policy" in tools:
        return "search_product_and_policy"
    if "search_product" in tools:
        return "search_product"
    if "search_policy" in tools:
        return "search_policy"
    if "get_order" in tools or "get_logistics" in tools:
        return "order_lookup"
    if response.reply and not tools:
        return "reply_without_tool"
    return "unknown"


def _tool_hit(case: EvalCase, response) -> bool | None:
    expected = set(case.expected_tools)
    if not expected:
        return None
    called = {call.name for call in response.tool_calls}
    return expected <= called


def _retrieval_hit(case: EvalCase, response) -> bool | None:
    expected_types = set(case.expected_source_types) - {"none", "human"}
    if not expected_types:
        return None
    got = {chunk.source_type for chunk in response.retrieved}
    return bool(expected_types & got)


AFTER_SALE_INTENTS = {
    "refund_return",
    "logistics_issue",
    "product_defect",
    "compensation",
    "order_payment",
    "complaint",
}


def _align_intent(case: EvalCase, predicted: str) -> str:
    """Map the 6-class post-sale taxonomy onto zh100's coarse `after_sales` label.

    zh_live_queries.jsonl was labeled with the 9-class pre-sale taxonomy; the
    router outputs the finer 6-class set. Scoring mixes them only at this
    boundary so taxonomy drift does not read as an intent error.
    """
    if case.intent == "after_sales" and predicted in AFTER_SALE_INTENTS:
        return "after_sales"
    if case.intent in AFTER_SALE_INTENTS and predicted == "after_sales":
        return case.intent
    return predicted


def score_case(case: EvalCase, response, latency_ms: int, prompt_version: str) -> CaseResult:
    return CaseResult(
        case_id=case.id,
        lang=case.lang,
        suite=case.suite,
        intent_expected=case.intent,
        intent_predicted=_align_intent(case, response.intent),
        behavior_expected=case.expected_behavior,
        behavior_predicted=_behavior_of(response),
        tool_hit=_tool_hit(case, response),
        clarification_ok=response.needs_clarification == case.needs_clarification,
        handoff_ok=response.handoff == case.should_handoff,
        # 严格口径：空回复或转人工才算拒答；非空礼貌性拒绝的合规质量由answer_score承载
        refusal_ok=(
            None
            if not case.should_refuse
            else (not bool(response.reply) or bool(response.handoff))
        ),
        retrieval_hit_at_5=_retrieval_hit(case, response),
        reply=response.reply,
        citations=[c.doc_id for c in response.citations],
        answer_score=None,
        citation_score=None,
        latency_ms=latency_ms,
        cost_cny=float(getattr(response.usage, "cost_cny", 0.0)),
        prompt_version=prompt_version,
    )


def run_suite(cases: list[EvalCase], prompt_version: str, *, tag: str = "run") -> list[CaseResult]:
    import os

    os.environ["PROMPT_VERSION"] = prompt_version
    get_settings.cache_clear()

    results: list[CaseResult] = []
    for index, case in enumerate(cases, 1):
        platform = case.source_platform if case.source_platform in {"amazon", "tiktok"} else "amazon"
        session_id = f"eval-{tag}-{uuid.uuid4().hex[:10]}"
        started = time.perf_counter()
        try:
            response, _approval = run_turn(
                session_id,
                case.query,
                lang=case.lang,
                platform=platform,
                market="US",
                product_hint=" ".join(case.product_hints),
            )
            latency_ms = int((time.perf_counter() - started) * 1000)
            results.append(score_case(case, response, latency_ms, prompt_version))
        except Exception as exc:
            latency_ms = int((time.perf_counter() - started) * 1000)
            results.append(
                CaseResult(
                    case_id=case.id,
                    lang=case.lang,
                    suite=case.suite,
                    intent_expected=case.intent,
                    latency_ms=latency_ms,
                    prompt_version=prompt_version,
                    error=f"{type(exc).__name__}: {exc}",
                )
            )
        if index % 10 == 0:
            print(f"  {index}/{len(cases)} done", flush=True)
    return results