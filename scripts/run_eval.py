"""CLI: run an eval suite.

Examples:
  python scripts/run_eval.py --suite zh --prompt-version v2 --tag zh-v2
  python scripts/run_eval.py --suite zh --prompt-version v1 --tag zh-v1 --limit 100
  python scripts/run_eval.py --compare zh-v1 zh-v2
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402
from app.eval.metrics import compare  # noqa: E402
from app.eval.report import save_run  # noqa: E402
from app.eval.runner import load_cases, run_suite  # noqa: E402

SUITE_FILES = {
    "zh": "zh_live_queries.jsonl",
    "en": "en_live_queries.jsonl",
    "aftersale": "after_sales_tickets.jsonl",
    "safety": "safety_adversarial.jsonl",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", default="zh", choices=sorted(SUITE_FILES))
    parser.add_argument("--prompt-version", default="v2")
    parser.add_argument("--tag", default="")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--compare", nargs=2, metavar=("TAG_A", "TAG_B"))
    parser.add_argument(
        "--keep-tickets",
        action="store_true",
        help="默认跑批前清空工单表；加这个开关则保留",
    )
    parser.add_argument(
        "--no-judge",
        action="store_true",
        help="跳过LLM-judge（答案/引用正确率保持为空）",
    )
    args = parser.parse_args()

    settings = get_settings()
    if args.compare:
        runs = {}
        for tag in args.compare:
            path = settings.data_dir / "eval_runs" / f"{tag}.json"
            if not path.exists():
                raise SystemExit(f"missing run: {path}")
            runs[tag] = json.loads(path.read_text(encoding="utf-8"))["summary"]
        rows = compare(runs)
        print(f"{'metric':<26}{args.compare[0]:>14}{args.compare[1]:>14}{'delta':>12}")
        for row in rows:
            a, b, d = row.get(args.compare[0]), row.get(args.compare[1]), row.get("delta", "")
            print(f"{row['metric']:<26}{str(a):>14}{str(b):>14}{str(d):>12}")
        return

    path = settings.eval_dir / SUITE_FILES[args.suite]
    if not path.exists():
        raise SystemExit(f"eval file not found: {path}")
    cases = load_cases(path, limit=args.limit or None)
    tag = args.tag or f"{args.suite}-{args.prompt_version}"
    if not args.keep_tickets:
        import sqlite3

        db = settings.data_dir / "app.db"
        if db.exists():
            try:
                with sqlite3.connect(db) as conn:
                    conn.execute("DELETE FROM tickets")
                print("[note] 已清空工单表（加 --keep-tickets 可保留）")
            except sqlite3.Error as exc:
                print(f"[warn] 清空工单表失败，继续跑批：{exc}")
    print(f"[run] suite={args.suite} cases={len(cases)} prompt={args.prompt_version} tag={tag}")
    results = run_suite(cases, args.prompt_version, tag=tag)
    judge_stats = None
    if not args.no_judge:
        from app.eval.judge import judge_suite

        cases_by_id = {case.id: case for case in cases}
        judge_stats = judge_suite(cases_by_id, results)
        print(
            f"[judge] judged={judge_stats['judged']} skipped={judge_stats['skipped']} "
            f"model={judge_stats['judge_model']} available={judge_stats['available']}"
        )
    json_path = save_run(
        tag, results, args.prompt_version, judge_stats=judge_stats,
        queries={case.id: case.query for case in cases},
    )
    print(f"[done] report: {json_path}")
    print(f"[done] markdown: {json_path.with_suffix('.md')}")


if __name__ == "__main__":
    main()