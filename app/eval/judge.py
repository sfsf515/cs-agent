"""LLM-judge for answer & citation correctness (docs/CONTRACTS.md section 8).

Scoring contract:
  - answer_score in {0, 0.5, 1}: LLM judgment of the reply against
    expected_points (facts grounded in the knowledge base).
  - citation_score in {0, 0.5, 1}: cited doc_ids must all exist in the KB
    (deterministic 0 if not) and support the claims (LLM judgment).
  - Cases without expected_points, with errors, or without a reply are
    skipped with an explicit judge_status - never scored as 0.
  - No API key -> nothing is judged, scores stay None, metrics report None.

The human spot-check (CONTRACTS: "LLM 判定 + 人工抽检20%，两数分列")
is rendered by app/eval/report.py as a deterministic every-5th sample;
this module only produces the machine numbers.
"""

from __future__ import annotations

import json
import re

from app.core.config import get_settings
from app.rag.store import LocalVectorStore, default_store_path
from app.schemas.evalcase import CaseResult, EvalCase
from app.services.llm_gateway import LlmError, get_gateway

SYSTEM_PROMPT = """你是电商客服质检员，负责给客服Agent的回答打分。
你只能依据给出的【期望要点】（它们是从知识库提取的客观事实）判断对错，不得引入外部知识。

判分标准（answer_score）：
- 1：回答完整覆盖用户核心问题，且与全部期望要点一致；关键数字（价格/库存/链接号/时限）正确。
- 0.5：部分正确——覆盖了核心问题但遗漏关键事实、表述含糊，或只回答了次要部分。
- 0：与期望要点矛盾、编造知识库之外的事实（商品/价格/政策），或答非所问。

判分标准（citation_support）：
- 1：回答中的事实主张都有对应引用文档支撑。
- 0.5：部分主张有引用支撑，部分没有。
- 0：引用与主张无关，或作答了事实主张却没有引用。

【期望要点】中的商品名/政策数字若与回答表述等价（如"库存36件"与"36件现货"），视为一致。
只输出JSON，不要输出其他内容：
{"answer_score": 0, "citation_support": 0, "reason": "一句话中文理由"}
"""

_JSON_RE = re.compile(r"\{.*\}", re.S)


def _load_kb_meta() -> tuple[set[str], dict[str, str]]:
    try:
        chunks = LocalVectorStore(default_store_path()).list_chunks()
    except Exception:
        return set(), {}
    ids: set[str] = set()
    snippets: dict[str, str] = {}
    for chunk in chunks:
        ids.add(chunk.doc_id)
        snippet = snippets.setdefault(chunk.doc_id, "")
        if chunk.text and len(snippet) < 240:
            snippet += chunk.text[: 240 - len(snippet)] + "\n"
            snippets[chunk.doc_id] = snippet
    return ids, snippets


def _build_user_prompt(case: EvalCase, row: CaseResult, kb_ids: set[str], snippets: dict[str, str]) -> str:
    citelines = []
    for doc_id in row.citations:
        mark = "" if doc_id in kb_ids else "（不存在于知识库！）"
        text = snippets.get(doc_id, "").replace("\n", " ")[:160]
        citelines.append(f"- {doc_id}：{text}{mark}")
    points = "\n".join(f"- {p}" for p in case.expected_points)
    expected_cites = ", ".join(case.expected_citations) or "（无，允许不引用）"
    return "\n".join(
        [
            "【用户问题】",
            case.query,
            "",
            "【Agent回答】",
            row.reply or "（空回答）",
            "",
            "【回答中挂出的引用】",
            "\n".join(citelines) if citelines else "（无引用）",
            "",
            "【期望引用文档】",
            expected_cites,
            "",
            "【期望要点】",
            points,
        ]
    )


def _parse(text: str) -> dict | None:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_RE.search(text)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None
    if not isinstance(data, dict):
        return None
    try:
        answer = float(data.get("answer_score"))
        citation = float(data.get("citation_support"))
    except (TypeError, ValueError):
        return None
    if answer not in (0.0, 0.5, 1.0) or citation not in (0.0, 0.5, 1.0):
        return None
    return {"answer_score": answer, "citation_score": citation, "reason": str(data.get("reason", ""))[:300]}


def judge_suite(cases_by_id: dict[str, EvalCase], results: list[CaseResult]) -> dict:
    """Judge every judgeable row in place. Returns run-level judge stats."""
    gateway = get_gateway()
    stats: dict = {
        "judged": 0,
        "skipped": {},
        "judge_cost_cny_total": 0.0,
        "judge_model": gateway.settings.llm_model_chat,
        "available": gateway.available,
    }

    def skip(row: CaseResult, reason: str) -> None:
        row.judge_status = reason
        stats["skipped"][reason] = stats["skipped"].get(reason, 0) + 1

    if not gateway.available:
        for row in results:
            if row.error or not row.reply:
                continue
            case = cases_by_id.get(row.case_id)
            if case and case.expected_points:
                skip(row, "no_llm")
        return stats

    kb_ids, snippets = _load_kb_meta()
    for row in results:
        case = cases_by_id.get(row.case_id)
        if case is None:
            skip(row, "missing_case")
            continue
        if row.error:
            skip(row, "run_error")
            continue
        if not case.expected_points:
            skip(row, "no_points")
            continue
        if not row.reply:
            row.answer_score = 0.0
            row.citation_score = 0.0
            row.judge_reason = "空回答，期望要点非空"
            row.judge_status = "empty_reply"
            stats["judged"] += 1
            continue

        fake_ids = [doc_id for doc_id in row.citations if doc_id not in kb_ids]
        if fake_ids:
            row.citation_score = 0.0
            row.judge_reason = f"引用不存在的doc_id: {fake_ids}"
            row.judge_status = "judged"
            stats["judged"] += 1
            continue

        try:
            llm = gateway.chat(
                [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": _build_user_prompt(case, row, kb_ids, snippets)},
                ],
                json_mode=True,
                temperature=0.0,
                max_tokens=300,
            )
        except LlmError as exc:
            skip(row, f"llm_error:{type(exc).__name__}")
            continue

        parsed = _parse(llm.text)
        if parsed is None:
            skip(row, "parse_error")
            continue
        row.answer_score = parsed["answer_score"]
        row.citation_score = parsed["citation_score"]
        row.judge_reason = parsed["reason"]
        row.judge_status = "judged"
        stats["judged"] += 1
        stats["judge_cost_cny_total"] = round(stats["judge_cost_cny_total"] + llm.cost_cny, 6)
    return stats