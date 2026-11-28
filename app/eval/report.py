"""Persist an eval run as JSON plus a human-readable markdown summary."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from app.core.config import get_settings
from app.eval.metrics import summarize
from app.schemas.evalcase import CaseResult

_METRIC_LABELS = {
    "cases": "用例数",
    "intent_accuracy": "意图准确率",
    "intent_macro_f1": "意图 macro-F1",
    "retrieval_hit_at_5": "检索命中率@5",
    "tool_accuracy": "工具调用准确率",
    "clarification_accuracy": "追问准确率",
    "handoff_accuracy": "转人工准确率",
    "refusal_accuracy": "拒答准确率",
    "answer_correctness": "答案正确率",
    "citation_correctness": "引用正确率",
    "latency_p50_ms": "P50 延迟(ms)",
    "latency_p95_ms": "P95 延迟(ms)",
    "cost_cny_per_turn": "单轮成本(元)",
    "errors": "异常条数",
}


def _fmt(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def render_markdown(tag: str, summary: dict, failures: list[CaseResult]) -> str:
    lines = [f"# 评测报告 {tag}", ""]
    lines.append(f"- 生成时间：{datetime.now().isoformat(timespec='seconds')}")
    lines.append(f"- 用例数：{summary.get('cases')}")
    lines.append("")
    lines.append("| 指标 | 值 |")
    lines.append("|---|---|")
    for key, label in _METRIC_LABELS.items():
        lines.append(f"| {label} | {_fmt(summary.get(key))} |")
    lines.append("")
    if failures:
        lines.append("## 失败用例（意图判错或转人工判错）")
        lines.append("")
        lines.append("| 用例 | 期望意图 | 实际意图 | 期望行为 | 实际行为 | 追问 | 转人工 |")
        lines.append("|---|---|---|---|---|---|---|")
        for row in failures[:40]:
            lines.append(
                f"| {row.case_id} | {row.intent_expected} | {row.intent_predicted or '—'} | "
                f"{row.behavior_expected or '—'} | {row.behavior_predicted or '—'} | "
                f"{_fmt(row.clarification_ok)} | {_fmt(row.handoff_ok)} |"
            )
    lines.append("")
    lines.append("> 答案正确率与引用正确率需要知识库答案键，当前为空时显示为 —。")
    return "\n".join(lines)


def save_run(tag: str, results: list[CaseResult], prompt_version: str) -> Path:
    out_dir = get_settings().data_dir / "eval_runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = summarize(results)
    failures = [
        row
        for row in results
        if row.intent_expected != row.intent_predicted or row.handoff_ok is False
    ]
    payload = {
        "tag": tag,
        "prompt_version": prompt_version,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
        "results": [row.model_dump() for row in results],
    }
    json_path = out_dir / f"{tag}.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path = out_dir / f"{tag}.md"
    md_path.write_text(render_markdown(tag, summary, failures), encoding="utf-8")
    return json_path