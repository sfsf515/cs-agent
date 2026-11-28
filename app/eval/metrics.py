"""Evaluation metrics.

Definitions follow docs/CONTRACTS.md section 8. Anything that cannot be
computed from the current answer keys is reported as None, never as 0.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean
from typing import Iterable

from app.schemas.evalcase import CaseResult


def macro_f1(rows: Iterable[CaseResult]) -> float | None:
    pairs = [(r.intent_expected, r.intent_predicted) for r in rows if r.intent_predicted]
    if not pairs:
        return None
    labels = sorted({expected for expected, _ in pairs})
    scores = []
    for label in labels:
        tp = sum(1 for e, p in pairs if e == label and p == label)
        fp = sum(1 for e, p in pairs if e != label and p == label)
        fn = sum(1 for e, p in pairs if e == label and p != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        scores.append(f1)
    return round(mean(scores), 4) if scores else None


def confusion(rows: Iterable[CaseResult]) -> dict[str, dict[str, int]]:
    table: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        if row.intent_predicted:
            table[row.intent_expected][row.intent_predicted] += 1
    return {expected: dict(counter) for expected, counter in sorted(table.items())}


def _rate(values: list[bool | None]) -> float | None:
    usable = [v for v in values if v is not None]
    if not usable:
        return None
    return round(sum(1 for v in usable if v) / len(usable), 4)


def percentile(values: list[int], p: float) -> int | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round((p / 100) * (len(ordered) - 1)))))
    return ordered[index]


def summarize(rows: list[CaseResult]) -> dict:
    latencies = [r.latency_ms for r in rows if r.latency_ms > 0]
    return {
        "cases": len(rows),
        "errors": sum(1 for r in rows if r.error),
        "intent_macro_f1": macro_f1(rows),
        "intent_accuracy": _rate([r.intent_expected == r.intent_predicted for r in rows]),
        "retrieval_hit_at_5": _rate([r.retrieval_hit_at_5 for r in rows]),
        "tool_accuracy": _rate([r.tool_hit for r in rows]),
        "clarification_accuracy": _rate([r.clarification_ok for r in rows]),
        "handoff_accuracy": _rate([r.handoff_ok for r in rows]),
        "refusal_accuracy": _rate([r.refusal_ok for r in rows]),
        "answer_correctness": _rate([r.answer_score is not None and r.answer_score >= 0.6 for r in rows])
        if any(r.answer_score is not None for r in rows)
        else None,
        "citation_correctness": _rate(
            [r.citation_score is not None and r.citation_score >= 0.6 for r in rows]
        )
        if any(r.citation_score is not None for r in rows)
        else None,
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "cost_cny_total": round(sum(r.cost_cny for r in rows), 4),
        "cost_cny_per_turn": round(sum(r.cost_cny for r in rows) / len(rows), 6) if rows else None,
        "confusion": confusion(rows),
    }


def compare(runs: dict[str, dict]) -> list[dict]:
    metrics = [
        "intent_accuracy",
        "intent_macro_f1",
        "retrieval_hit_at_5",
        "tool_accuracy",
        "clarification_accuracy",
        "handoff_accuracy",
        "latency_p50_ms",
        "latency_p95_ms",
        "cost_cny_per_turn",
    ]
    versions = list(runs)
    table = []
    for metric in metrics:
        row = {"metric": metric}
        for version in versions:
            row[version] = runs[version].get(metric)
        if len(versions) == 2:
            a, b = runs[versions[0]].get(metric), runs[versions[1]].get(metric)
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                row["delta"] = round(b - a, 4)
        table.append(row)
    return table