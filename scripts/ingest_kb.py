#!/usr/bin/env python
"""Ingest policy markdown + product catalog into the local kb sqlite store."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402
from app.rag.embedder import Embedder  # noqa: E402
from app.rag.ingest import ingest  # noqa: E402
from app.rag.store import LocalVectorStore, default_store_path  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Build the local KB vector store")
    parser.add_argument(
        "--kb-dir",
        default=str(settings.kb_dir),
        help="directory containing policy/ and product/catalog.jsonl",
    )
    parser.add_argument(
        "--store",
        default=str(default_store_path()),
        help="sqlite file for the local vector store",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="drop existing chunks before ingesting",
    )
    args = parser.parse_args(argv)

    store = LocalVectorStore(Path(args.store))
    embedder = Embedder()
    report = ingest(
        Path(args.kb_dir), store=store, embedder=embedder, reset=args.reset
    )
    payload = report.model_dump()
    payload["store"] = str(store.path)
    payload["embedder"] = embedder.name
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not report.errors else 1


if __name__ == "__main__":
    raise SystemExit(main())