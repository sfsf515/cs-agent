"""Eval endpoints for the workbench dashboard.

Runs execute in a background thread; the dashboard polls /runs/{run_id}.
The run payload mirrors frontend/src/api/types.ts (EvalRun) so the UI needs
no translation layer.
"""

from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from app.core.config import get_settings
from app.eval.metrics import summarize
from app.eval.report import save_run
from app.eval.runner import load_cases, run_suite
from app.schemas.evalcase import EvalRunRequest

router = APIRouter(prefix="/eval", tags=["eval"])

SUITE_FILES = {
    "zh": "zh_live_queries.jsonl",
    "en": "en_live_queries.jsonl",
    "aftersale": "after_sales_tickets.jsonl",
    "safety": "safety_adversarial.jsonl",
}


class EvalRunResponse(BaseModel):
    run_id: str
    status: Literal["running", "completed", "failed"]
    suite: str
    lang: str = ""
    prompt_version: str
    limit: int
    created_at: str
    completed_at: str | None = None
    case_count: int = 0
    metrics: dict | None = None
    cases: list[dict] = []
    error: str | None = None


_runs: dict[str, EvalRunResponse] = {}
_lock = threading.Lock()


def _frontend_metrics(summary: dict) -> dict:
    return {
        "intent_macro_f1": summary.get("intent_macro_f1"),
        "retrieval_hit_at_5": summary.get("retrieval_hit_at_5"),
        "tool_accuracy": summary.get("tool_accuracy"),
        "clarification_accuracy": summary.get("clarification_accuracy"),
        "handoff_accuracy": summary.get("handoff_accuracy"),
        "refusal_accuracy": summary.get("refusal_accuracy"),
        "answer_correctness": summary.get("answer_correctness"),
        "answer_correctness_manual": None,
        "citation_correctness": summary.get("citation_correctness"),
        "latency_p50_ms": summary.get("latency_p50_ms"),
        "latency_p95_ms": summary.get("latency_p95_ms"),
        "cost_per_turn_cny": summary.get("cost_cny_per_turn"),
    }


def _join_cases(cases, results) -> list[dict]:
    case_by_id = {case.id: case for case in cases}
    joined = []
    for result in results:
        row = result.model_dump()
        case = case_by_id.get(result.case_id)
        if case is not None:
            row.update(
                {
                    "query": case.query,
                    "expected_behavior": case.expected_behavior,
                    "expected_tools": case.expected_tools,
                    "expected_citations": case.expected_citations,
                    "should_handoff": case.should_handoff,
                    "needs_clarification": case.needs_clarification,
                }
            )
        joined.append(row)
    return joined


def _store(updated: EvalRunResponse) -> None:
    with _lock:
        _runs[updated.run_id] = updated


def _execute(run_id: str, request: EvalRunRequest) -> None:
    settings = get_settings()
    path = settings.eval_dir / SUITE_FILES[request.suite]
    created_at = _runs[run_id].created_at
    try:
        cases = load_cases(path, limit=request.limit or None)
        results = run_suite(cases, request.prompt_version, tag=f"api-{run_id}")
        from app.eval.judge import judge_suite

        judge_stats = judge_suite({case.id: case for case in cases}, results)
        summary = summarize(results)
        save_run(
            f"api-{run_id}",
            results,
            request.prompt_version,
            judge_stats=judge_stats,
            queries={case.id: case.query for case in cases},
        )
        _store(
            EvalRunResponse(
                run_id=run_id,
                status="completed",
                suite=request.suite,
                prompt_version=request.prompt_version,
                limit=request.limit or 0,
                created_at=created_at,
                completed_at=datetime.now().isoformat(timespec="seconds"),
                case_count=len(results),
                metrics=_frontend_metrics(summary),
                cases=_join_cases(cases, results),
            )
        )
    except Exception as exc:
        _store(
            EvalRunResponse(
                run_id=run_id,
                status="failed",
                suite=request.suite,
                prompt_version=request.prompt_version,
                limit=request.limit or 0,
                created_at=created_at,
                completed_at=datetime.now().isoformat(timespec="seconds"),
                error=f"{type(exc).__name__}: {exc}",
            )
        )


@router.post("/run", response_model=EvalRunResponse)
def start_run(request: EvalRunRequest, background: BackgroundTasks) -> EvalRunResponse:
    run_id = uuid.uuid4().hex[:12]
    info = EvalRunResponse(
        run_id=run_id,
        status="running",
        suite=request.suite,
        prompt_version=request.prompt_version,
        limit=request.limit or 0,
        created_at=datetime.now().isoformat(timespec="seconds"),
    )
    _store(info)
    background.add_task(_execute, run_id, request)
    return info


@router.get("/runs/{run_id}", response_model=EvalRunResponse)
def get_run(run_id: str) -> EvalRunResponse:
    with _lock:
        info = _runs.get(run_id)
    if info is None:
        raise HTTPException(status_code=404, detail="run not found")
    return info


@router.get("/compare")
def compare_runs(versions: str) -> dict:
    """/api/eval/compare?versions=zh-v1,zh-v2 reads saved runs from data/eval_runs."""
    settings = get_settings()
    tags = [tag.strip() for tag in versions.split(",") if tag.strip()]
    if len(tags) < 2:
        raise HTTPException(status_code=422, detail="need at least two tags")
    summaries: dict[str, dict] = {}
    for tag in tags:
        path = settings.data_dir / "eval_runs" / f"{tag}.json"
        if not path.exists():
            raise HTTPException(status_code=404, detail=f"missing run: {tag}")
        summaries[tag] = json.loads(path.read_text(encoding="utf-8"))["summary"]

    metric_keys = [
        ("intent_accuracy", "intent_accuracy"),
        ("intent_macro_f1", "intent_macro_f1"),
        ("retrieval_hit_at_5", "retrieval_hit_at_5"),
        ("tool_accuracy", "tool_accuracy"),
        ("clarification_accuracy", "clarification_accuracy"),
        ("handoff_accuracy", "handoff_accuracy"),
        ("answer_correctness", "answer_correctness"),
        ("citation_correctness", "citation_correctness"),
        ("latency_p50_ms", "latency_p50_ms"),
        ("latency_p95_ms", "latency_p95_ms"),
        ("cost_cny_per_turn", "cost_per_turn_cny"),
    ]
    metrics = [
        {"key": front_key, "values": {tag: summaries[tag].get(back_key) for tag in tags}}
        for back_key, front_key in metric_keys
    ]
    return {"versions": tags, "metrics": metrics}