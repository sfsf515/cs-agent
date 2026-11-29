"""LangGraph wiring.

route_intent -> (retrieve_product | retrieve_policy | order_lookup | clarify | smalltalk)
             -> compose -> (propose_coupon | handoff | remember) -> END
"""

from __future__ import annotations

import time
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.agent import nodes
from app.agent.state import AgentState
from app.core.config import get_settings
from app.schemas.chat import ChatResponse, Citation, RetrievedChunk, ToolCallRecord

COUPON_AMOUNT_USD = 5.0
_ALLOWED_CITATION_TYPES = {"product", "policy", "faq", "ticket"}
_TOOL_RECORD_FIELDS = {
    "name",
    "arguments",
    "result_summary",
    "ok",
    "latency_ms",
    "requires_approval",
}


def remember(state: AgentState) -> AgentState:
    history = list(state.get("history") or [])
    history.append({"role": "user", "content": state.get("message", "")})
    if state.get("reply"):
        history.append({"role": "assistant", "content": state["reply"]})
    return {**state, "history": history[-8:]}


def propose_coupon(state: AgentState) -> AgentState:
    arguments = {
        "order_id": state.get("order_id", ""),
        "amount": COUPON_AMOUNT_USD,
        "reason": "service_recovery",
    }
    decision = interrupt(
        {
            "tool_name": "issue_coupon",
            "arguments": arguments,
            "reason": "写操作需要人工审批",
        }
    )
    approved = bool(decision.get("approved")) if isinstance(decision, dict) else bool(decision)
    if not approved:
        return {**state, "pending_approval": None}

    record, data = nodes._run_tool(state, "issue_coupon", **arguments)
    lang = state.get("lang", "zh")
    amount = data.get("amount_usd", COUPON_AMOUNT_USD)
    code = data.get("coupon_code", "")
    suffix = (
        f"已发放 {amount} 美元补偿券，券码 {code}。"
        if lang == "zh"
        else f"Issued a ${amount} compensation coupon, code {code}."
    )
    return {
        **state,
        "reply": f"{(state.get('reply') or '').strip()}\n\n{suffix}".strip(),
        "tool_calls": [*(state.get("tool_calls") or []), record],
        "pending_approval": None,
    }


def after_compose(state: AgentState) -> str:
    if state.get("intent") == "compensation" and state.get("order_id"):
        return "propose_coupon"
    return nodes.should_handoff(state)


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("route_intent", nodes.route_intent)
    graph.add_node("retrieve_product", nodes.retrieve_product)
    graph.add_node("retrieve_policy", nodes.retrieve_policy)
    graph.add_node("order_lookup", nodes.order_lookup)
    graph.add_node("clarify", nodes.clarify)
    graph.add_node("smalltalk", nodes.smalltalk)
    graph.add_node("compose", nodes.compose)
    graph.add_node("propose_coupon", propose_coupon)
    graph.add_node("handoff_to_human", nodes.handoff)
    graph.add_node("remember", remember)

    graph.add_edge(START, "route_intent")
    graph.add_conditional_edges(
        "route_intent",
        nodes.next_step,
        {
            "retrieve_product": "retrieve_product",
            "retrieve_policy": "retrieve_policy",
            "order_lookup": "order_lookup",
            "clarify": "clarify",
            "smalltalk": "smalltalk",
        },
    )
    graph.add_edge("order_lookup", "retrieve_policy")
    graph.add_edge("retrieve_product", "compose")
    graph.add_edge("retrieve_policy", "compose")
    graph.add_edge("clarify", "remember")
    graph.add_edge("smalltalk", "remember")
    graph.add_conditional_edges(
        "compose",
        after_compose,
        {
            "propose_coupon": "propose_coupon",
            "handoff": "handoff_to_human",
            "end": "remember",
        },
    )
    graph.add_edge("propose_coupon", "remember")
    graph.add_edge("handoff_to_human", "remember")
    graph.add_edge("remember", END)

    return graph.compile(checkpointer=MemorySaver())


_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


def _config(session_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": session_id}}


def pending_approval_of(session_id: str) -> dict | None:
    """Interrupt payloads live in the checkpoint's pending tasks, not in the
    state dict that invoke() returns."""
    graph = get_graph()
    snapshot = graph.get_state(_config(session_id))
    for task in getattr(snapshot, "tasks", None) or ():
        for item in getattr(task, "interrupts", None) or ():
            value = getattr(item, "value", None)
            if isinstance(value, dict):
                return value
    return None


def to_response(state: dict, latency_ms: int) -> ChatResponse:
    settings = get_settings()
    citations = []
    for item in state.get("citations") or []:
        source_type = item.get("source_type", "policy")
        if source_type not in _ALLOWED_CITATION_TYPES:
            source_type = "policy"
        citations.append(
            Citation(
                doc_id=item.get("doc_id", ""),
                title=item.get("title", ""),
                source_type=source_type,
                section=item.get("section", ""),
                snippet=item.get("snippet", ""),
            )
        )
    tool_calls = [
        ToolCallRecord(**{k: v for k, v in record.items() if k in _TOOL_RECORD_FIELDS})
        for record in (state.get("tool_calls") or [])
    ]
    retrieved = [
        RetrievedChunk(
            doc_id=item.get("doc_id", ""),
            title=item.get("title", ""),
            section=item.get("section", ""),
            score=float(item.get("score", 0.0)),
            source_type=item.get("source_type", (state.get("source_types") or ["policy"])[0]),
        )
        for item in (state.get("hits") or [])
    ]
    return ChatResponse(
        session_id=state.get("session_id", ""),
        reply=state.get("reply", ""),
        lang=state.get("lang", "zh"),
        intent=state.get("intent", ""),
        citations=citations,
        retrieved=retrieved,
        tool_calls=tool_calls,
        needs_clarification=bool(state.get("need_clarification")),
        handoff=bool(state.get("handoff")),
        handoff_reason=state.get("handoff_reason") or None,
        ticket_id=state.get("ticket_id") or None,
        usage=state.get("usage") or {},
        latency_ms=latency_ms,
        prompt_version=settings.prompt_version,
    )


def run_turn(
    session_id: str,
    message: str,
    *,
    lang: str | None = None,
    platform: str = "amazon",
    market: str = "US",
    product_hint: str = "",
) -> tuple[ChatResponse, dict | None]:
    """Return (response, approval_request). approval_request is set when paused."""
    graph = get_graph()
    started = time.perf_counter()
    state = graph.invoke(
        {
            "session_id": session_id,
            "message": message,
            "lang": lang or "",
            "platform": platform,
            "market": market,
            "product_hint": product_hint,
        },
        _config(session_id),
    )
    latency_ms = int((time.perf_counter() - started) * 1000)
    return to_response(state, latency_ms), pending_approval_of(session_id)


def resume_turn(
    session_id: str, approved: bool, note: str = ""
) -> tuple[ChatResponse, dict | None]:
    graph = get_graph()
    started = time.perf_counter()
    state = graph.invoke(
        Command(resume={"approved": approved, "note": note}), _config(session_id)
    )
    latency_ms = int((time.perf_counter() - started) * 1000)
    return to_response(state, latency_ms), pending_approval_of(session_id)