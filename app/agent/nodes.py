"""Graph nodes: route -> retrieve/tool/clarify/smalltalk -> compose -> handoff.

Every node degrades to a rule-based path when DASHSCOPE_API_KEY is absent, so
routing and retrieval can still be evaluated offline.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from app.agent import prompts
from app.agent.state import AgentState
from app.core.config import get_settings
from app.core.lang import resolve as resolve_lang
from app.schemas.chat import ALL_INTENTS
from app.services.llm_gateway import LlmError, get_gateway
from app.tools.registry import requires_approval, run_tool

PRODUCT_INTENTS = {
    "restock_availability",
    "price_link",
    "material",
    "size_fit",
    "styling",
    "product_lookup_ambiguous",
}
POLICY_INTENTS = {
    "shipping",
    "after_sales",
    "refund_return",
    "logistics_issue",
    "product_defect",
    "compensation",
    "order_payment",
    "complaint",
}
ORDER_REQUIRED = {"logistics_issue"}
ORDER_AWARE = {"logistics_issue", "order_payment", "refund_return", "compensation"}
AUTO_HANDOFF = {"complaint", "product_defect"}
ORDER_AWARE = {"logistics_issue", "order_payment", "refund_return", "compensation"}
MAX_EVIDENCE_CHARS = 1400

CITATION_RE = re.compile(r"\[([A-Za-z0-9_\-:.]+)\]")
ORDER_ID_RE = re.compile(r"\b(?:[A-Z]{2,4}-?)?\d{8,}\b")

_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("complaint", re.compile(r"投诉|差评|维权|曝光|起诉|complaint|refund me now|lawyer", re.I)),
    ("product_defect", re.compile(r"破损|瑕疵|坏了|错发|少发|漏发|defect|damaged|broken|wrong item", re.I)),
    ("refund_return", re.compile(r"退货|退款|退换|换货|return|refund|exchange", re.I)),
    ("logistics_issue", re.compile(r"没收到|未收到|丢件|丢了|包裹|物流|快递|tracking|not received|lost|delay", re.I)),
    ("compensation", re.compile(r"补偿|赔付|差价|优惠券|compensat|coupon|price difference", re.I)),
    ("order_payment", re.compile(r"支付|付款|扣款|重复下单|payment|charged|checkout", re.I)),
    ("styling", re.compile(r"怎么搭|搭配|配什么|配啥|style with|pair with|match", re.I)),
    ("size_fit", re.compile(r"衣长|尺码|码数|几码|身高|体重|size|fit|measurement", re.I)),
    ("material", re.compile(r"面料|材质|加绒|起球|厚吗|薄吗|成分|fabric|material|fleece|pilling", re.I)),
    ("shipping", re.compile(r"发货|物流|运费|包邮|多久到|shipping|delivery|free shipping|ship from", re.I)),
    ("after_sales", re.compile(r"运费险|售后|退换规则|退货政策|return policy|warranty", re.I)),
    ("price_link", re.compile(r"多少钱|价格|几号|开价|优惠|price|how much|which link|discount", re.I)),
    ("restock_availability", re.compile(r"还有吗|补货|什么时候上|上链接|上架|蹲|restock|back in stock|sold out|when.*available", re.I)),
    ("banter_support", re.compile(r"喜欢|可爱|好看|求揪|铁粉|支持|love it|cute|so pretty|nice", re.I)),
]


def _rule_route(message: str) -> tuple[str, float]:
    for intent, pattern in _RULES:
        if pattern.search(message):
            return intent, 0.55
    return "product_lookup_ambiguous", 0.3


CATEGORY_TERM_RE = re.compile(
    r"外套|马甲|裤|裙|毛衣|羽绒|袜|打底|牛仔|棉服|大衣|卫衣|衬衫|背心|套装|睡衣|围巾|手套|鞋|包|t恤"
    r"|jean|pant|skirt|dress|coat|jacket|sweater|hoodie|scarf|sock|shirt",
    re.I,
)

PRODUCT_TERM_RE_EN = re.compile(
    r"\b(bags?|outfits?|pieces?|vests?|tops?|blouses?|cardigans?|leggings?|gloves?"
    r"|puffers?|down jackets?|fabrics?)\b",
    re.I,
)


def _has_product_reference(message: str) -> bool:
    """True when the message names something a catalog lookup could resolve."""
    if CATEGORY_TERM_RE.search(message) or PRODUCT_TERM_RE_EN.search(message):
        return True
    try:
        from app.tools.product import _alias_map

        lowered = message.lower()
        return any(alias in lowered for alias in _alias_map())
    except Exception:
        return False


def _accumulate(state: AgentState, usage: dict[str, float]) -> dict[str, float]:
    current = dict(state.get("usage") or {})
    for key, value in usage.items():
        current[key] = round(current.get(key, 0.0) + float(value), 6)
    return current


# ---------------------------------------------------------------- routing


def route_intent(state: AgentState) -> AgentState:
    message = state.get("message", "")
    lang = state.get("lang") or resolve_lang(message, get_settings().lang_mode)
    gateway = get_gateway()
    preset_hint = state.get("product_hint", "")

    intent, confidence, need_clarify, product_hint, order_id, reason = (
        "",
        0.0,
        False,
        "",
        "",
        "rule fallback",
    )
    usage = {}

    if gateway.available:
        user_block = (
            f"platform={state.get('platform')}\nmarket={state.get('market')}\n"
            f"message={message}"
            + (f"\nproduct_hint={preset_hint}" if preset_hint else "")
        )
        try:
            result = gateway.chat(
                [
                    {"role": "system", "content": prompts.router_system(lang, get_settings().prompt_version)},
                    {"role": "user", "content": user_block},
                ],
                model=get_settings().llm_model_router,
                json_mode=True,
                temperature=0.0,
                max_tokens=get_settings().llm_router_max_tokens,
                use_cache=True,
            )
            usage = result.usage()
            parsed = json.loads(result.text or "{}")
            intent = str(parsed.get("intent") or "")
            confidence = float(parsed.get("confidence") or 0.0)
            need_clarify = bool(parsed.get("need_clarification"))
            product_hint = str(parsed.get("product_hint") or "")
            order_id = str(parsed.get("order_id") or "")
            reason = str(parsed.get("reason") or "")
        except (LlmError, ValueError, TypeError):
            intent = ""

    if intent not in ALL_INTENTS:
        intent, confidence = _rule_route(message)
        reason = "rule fallback" if not gateway.available else "llm parse fallback"
        usage = usage or {}

    if not order_id:
        match = ORDER_ID_RE.search(message)
        if match:
            order_id = match.group(0)

    # 商品类意图但消息里没有任何可定位的商品线索 -> 必须追问，不许猜。
    # 调用方预置的 product_hint（如评测用例/上下文里的商品线索）视同可定位线索。
    # ambiguous 的追问在线路由下信任 LLM 的 need_clarification（提示词规则5/12教过），
    # 仅在离线规则降级时无条件强制，保住无 key 时的安全兜底。
    effective_hint = product_hint or preset_hint
    if intent == "product_lookup_ambiguous" and not gateway.available:
        need_clarify = True
    elif intent in PRODUCT_INTENTS and not _has_product_reference(message) and not effective_hint:
        need_clarify = True

    return {
        **state,
        # 每轮重置瞬时字段，避免 checkpointer 把上一轮的结果带进来
        "hits": [],
        "citations": [],
        "tool_calls": [],
        "reply": "",
        "handoff": False,
        "handoff_reason": "",
        "ticket_id": "",
        "pending_approval": None,
        "lang": lang,
        "intent": intent,
        "confidence": confidence,
        "need_clarification": need_clarify,
        "product_hint": product_hint or state.get("product_hint", ""),
        "order_id": order_id,
        "reason": reason,
        "usage": _accumulate(state, usage),
    }


def next_step(state: AgentState) -> str:
    intent = state.get("intent", "product_lookup_ambiguous")
    if intent == "banter_support":
        return "smalltalk"
    if state.get("need_clarification"):
        return "clarify"
    if intent in ORDER_AWARE and state.get("order_id"):
        return "order_lookup"
    if intent in ORDER_REQUIRED:
        return "clarify"
    if intent in POLICY_INTENTS:
        return "retrieve_policy"
    if intent in PRODUCT_INTENTS:
        return "retrieve_product"
    return "clarify"


# ------------------------------------------------------- retrieval / tools


def _to_evidence(result_data: dict[str, Any]) -> list[dict[str, Any]]:
    items = result_data.get("items") or []
    evidence: list[dict[str, Any]] = []
    for item in items:
        text = str(item.get("text") or "")[:MAX_EVIDENCE_CHARS]
        evidence.append(
            {
                "doc_id": item.get("doc_id"),
                "title": item.get("title", ""),
                "section": item.get("section", ""),
                "text": text,
                "score": item.get("score", 0.0),
            }
        )
    return evidence


def _run_tool(state: AgentState, name: str, **kwargs: Any) -> tuple[dict, dict]:
    started = time.perf_counter()
    result = run_tool(name, **kwargs)
    elapsed = int((time.perf_counter() - started) * 1000)
    record = {
        "name": name,
        "arguments": {k: v for k, v in kwargs.items() if v not in (None, "")},
        "ok": result.ok,
        "error": result.error,
        "latency_ms": elapsed,
        "requires_approval": requires_approval(name),
    }
    return record, (result.data if result.ok else {})


def retrieve_product(state: AgentState) -> AgentState:
    query = state.get("message", "")
    hint = state.get("product_hint")
    if hint and hint not in query:
        query = f"{query} {hint}"
    record, data = _run_tool(state, "search_product", query=query, limit=5)
    return {
        **state,
        "hits": _to_evidence(data),
        "source_types": ["product"],
        "tool_calls": [*(state.get("tool_calls") or []), record],
    }


def retrieve_policy(state: AgentState) -> AgentState:
    intent = state.get("intent", "")
    topic = {
        "refund_return": "return",
        "logistics_issue": "shipping",
        "order_payment": "payment",
        "compensation": "compensation",
        "shipping": "shipping",
        "after_sales": "return",
    }.get(intent)
    record, data = _run_tool(
        state,
        "search_policy",
        query=state.get("message", ""),
        topic=topic,
        platform=state.get("platform"),
        market=state.get("market"),
        limit=5,
    )
    return {
        **state,
        "hits": _to_evidence(data),
        "source_types": ["policy"],
        "tool_calls": [*(state.get("tool_calls") or []), record],
    }


def order_lookup(state: AgentState) -> AgentState:
    order_id = state.get("order_id", "")
    record, data = _run_tool(state, "get_order", order_id=order_id)
    calls = [*(state.get("tool_calls") or []), record]
    record2, data2 = _run_tool(state, "get_logistics", order_id=order_id)
    calls.append(record2)
    evidence = [
        {
            "doc_id": f"order:{order_id}",
            "title": "order",
            "section": "",
            "text": json.dumps(data, ensure_ascii=False),
            "score": 1.0,
        },
        {
            "doc_id": f"logistics:{order_id}",
            "title": "logistics",
            "section": "",
            "text": json.dumps(data2, ensure_ascii=False),
            "score": 1.0,
        },
    ]
    return {**state, "hits": evidence, "source_types": ["order"], "tool_calls": calls}


# --------------------------------------------------------------- replies


def clarify(state: AgentState) -> AgentState:
    lang = state.get("lang", "zh")
    return {
        **state,
        "reply": prompts.clarify_text(lang, state.get("intent", "")),
        "need_clarification": True,
        "citations": [],
    }


def smalltalk(state: AgentState) -> AgentState:
    lang = state.get("lang", "zh")
    return {**state, "reply": prompts.smalltalk_text(lang), "citations": [], "hits": []}


def _context_block(evidence: list[dict[str, Any]]) -> str:
    blocks = []
    for item in evidence:
        blocks.append(
            f"[{item['doc_id']}] {item.get('title', '')} / {item.get('section', '')}\n"
            f"{item.get('text', '')}"
        )
    return "\n\n".join(blocks) if blocks else "（无检索资料）"


def _template_answer(state: AgentState, evidence: list[dict[str, Any]]) -> str:
    lang = state.get("lang", "zh")
    if not evidence:
        return prompts.refuse_text(lang)
    first = evidence[0]
    snippet = re.sub(r"\s+", " ", first.get("text", "")).strip()
    snippet = snippet[:220].rstrip()
    if lang == "en":
        return f"According to [{first['doc_id']}]: {snippet}"
    return f"根据资料[{first['doc_id']}]：{snippet}"


def compose(state: AgentState) -> AgentState:
    evidence = state.get("hits") or []
    lang = state.get("lang", "zh")
    allowed = {item["doc_id"] for item in evidence if item.get("doc_id")}
    gateway = get_gateway()
    reply = ""
    usage = {}

    if gateway.available and evidence:
        history = state.get("history") or []
        messages = [{"role": "system", "content": prompts.answer_system(lang)}]
        for turn in history[-4:]:
            messages.append({"role": turn.get("role", "user"), "content": turn.get("content", "")})
        messages.append(
            {
                "role": "user",
                "content": (
                    f"【检索资料】\n{_context_block(evidence)}\n\n"
                    f"【用户问题】\n{state.get('message', '')}\n\n"
                    f"【意图】{state.get('intent', '')}"
                ),
            }
        )
        try:
            result = gateway.chat(
                messages, temperature=0.2, max_tokens=get_settings().llm_answer_max_tokens
            )
            reply = result.text
            usage = result.usage()
        except LlmError:
            reply = ""

    if not reply:
        reply = _template_answer(state, evidence)

    cited = [doc_id for doc_id in CITATION_RE.findall(reply) if doc_id in allowed]
    # 剔除模型自行编造的引用标记（常见于系统提示词里示例 id 的复制）
    for doc_id in CITATION_RE.findall(reply):
        if doc_id not in allowed:
            reply = reply.replace(f"[{doc_id}]", "").strip()
    citation_type = (state.get("source_types") or ["policy"])[0]
    if citation_type not in {"product", "policy", "faq", "ticket"}:
        citation_type = "policy"
    citations = []
    seen = set()
    for item in evidence:
        doc_id = item.get("doc_id")
        if doc_id in cited and doc_id not in seen:
            seen.add(doc_id)
            citations.append(
                {
                    "doc_id": doc_id,
                    "title": item.get("title", ""),
                    "source_type": citation_type,
                    "section": item.get("section", ""),
                    "snippet": item.get("text", "")[:160],
                }
            )

    return {
        **state,
        "reply": reply,
        "citations": citations,
        "usage": _accumulate(state, usage),
    }


def should_handoff(state: AgentState) -> str:
    intent = state.get("intent", "")
    if intent in AUTO_HANDOFF:
        return "handoff"
    if not state.get("hits") and (intent in POLICY_INTENTS or intent in PRODUCT_INTENTS):
        return "handoff"
    if not state.get("citations") and (intent in POLICY_INTENTS or intent in PRODUCT_INTENTS):
        return "handoff"
    return "end"


def handoff(state: AgentState) -> AgentState:
    lang = state.get("lang", "zh")
    reason = "no_evidence" if not state.get("hits") else f"intent:{state.get('intent')}"
    record, data = _run_tool(
        state,
        "handoff_human",
        session_id=state.get("session_id", ""),
        reason=reason,
        summary=state.get("message", "")[:300],
    )
    ticket_id = str(data.get("ticket_id") or "")
    prefix = prompts.handoff_prefix(lang, ticket_id) if ticket_id else ""
    reply = (state.get("reply") or "").strip()
    return {
        **state,
        "handoff": True,
        "handoff_reason": reason,
        "ticket_id": ticket_id,
        "reply": f"{reply}\n\n{prefix}".strip() if prefix else reply,
        "tool_calls": [*(state.get("tool_calls") or []), record],
    }