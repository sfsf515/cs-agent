"""Ingest policy markdown + product catalog into the vector store."""

import json
import re
from pathlib import Path

from app.core.config import get_settings
from app.core.lang import ZH, resolve
from app.rag.chunker import chunk_doc
from app.rag.embedder import Embedder
from app.rag.store import BaseVectorStore, LocalVectorStore, default_store_path
from app.schemas.kb import IngestReport, KBChunk, KBDoc

_HEADING_RE = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t]*$", re.MULTILINE)
_CJK_RE = re.compile(r"[一-鿿]")


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    lines = raw.lstrip("﻿").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, raw
    end = next((i for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), None)
    if end is None:
        return {}, raw
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        meta[key.strip()] = value
    return meta, "\n".join(lines[end + 1:])


def load_policy_file(path: str | Path) -> KBDoc:
    path = Path(path)
    meta, body = parse_frontmatter(path.read_text(encoding="utf-8-sig"))
    body = body.strip()
    doc_id = (meta.get("doc_id") or path.stem).strip()
    lang = (meta.get("lang") or "").strip().lower()
    if lang not in (ZH, "en"):
        lang = resolve(body or doc_id)
    heading = _HEADING_RE.search(body)
    title = (meta.get("title") or (heading.group(1) if heading else "") or path.stem).strip()
    return KBDoc(
        doc_id=doc_id,
        type="policy",
        platform=(meta.get("platform") or "internal").strip(),
        market=(meta.get("market") or "US").strip(),
        lang=lang,
        title=title,
        source_url=meta.get("source_url") or None,
        effective_date=meta.get("effective_date") or None,
        version=meta.get("version") or "",
        text=body,
    )


def _format_value(value: object) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, dict):
        parts = []
        for key, inner in value.items():
            label = str(key).replace("_", " ")
            if isinstance(inner, dict):
                detail = ", ".join(
                    f"{str(k).replace('_', ' ')} {v}" for k, v in inner.items()
                )
                parts.append(f"{label} ({detail})")
            else:
                parts.append(f"{label} {inner}")
        return "; ".join(parts)
    if isinstance(value, (list, tuple)):
        return ", ".join(str(item) for item in value)
    return str(value)


def _product_text(record: dict, sku: str, title: str, aliases: list[str]) -> str:
    lines = [f"SKU: {sku}", f"Title: {title}"]
    if aliases:
        lines.append("Aliases: " + ", ".join(aliases))
    for key in ("category", "color"):
        if record.get(key):
            lines.append(f"{key.title()}: {record[key]}")
    if record.get("price") is not None:
        lines.append(f"Price: {record['price']} {record.get('currency') or 'USD'}")
    if record.get("stock") is not None:
        lines.append(f"Stock: {record['stock']}")
    attributes = record.get("attributes")
    if isinstance(attributes, dict):
        for key, value in attributes.items():
            lines.append(f"{str(key).replace('_', ' ').title()}: {_format_value(value)}")
    if record.get("link_no") not in (None, ""):
        lines.append(f"Live link: {record['link_no']}")
    return "\n".join(lines)


def load_product_record(record: dict) -> KBDoc:
    sku = str(record.get("sku") or "").strip()
    if not sku:
        raise ValueError("missing sku")
    title = str(record.get("title") or sku).strip()
    aliases = [
        str(alias).strip()
        for alias in (record.get("aliases") or [])
        if str(alias).strip()
    ]
    has_cjk = any(_CJK_RE.search(part) for part in [title, *aliases])
    lang = str(record.get("lang") or "").strip().lower()
    if lang not in (ZH, "en"):
        lang = ZH if has_cjk else "en"
    return KBDoc(
        doc_id=f"product_{sku}",
        type="product",
        platform=str(record.get("platform") or "internal"),
        market=str(record.get("market") or "US"),
        lang=lang,
        title=title,
        text=_product_text(record, sku, title, aliases),
    )


def ingest(
    kb_dir: str | Path | None = None,
    *,
    store: BaseVectorStore | None = None,
    embedder: Embedder | None = None,
    reset: bool = False,
) -> IngestReport:
    settings = get_settings()
    root = Path(kb_dir) if kb_dir is not None else Path(settings.kb_dir)
    store = store if store is not None else LocalVectorStore(default_store_path())
    embedder = embedder if embedder is not None else Embedder()
    if reset:
        store.clear()

    report = IngestReport()
    docs: list[KBDoc] = []

    policy_dir = root / "policy"
    if policy_dir.is_dir():
        for path in sorted(policy_dir.glob("*.md")):
            if path.name.startswith("_"):
                report.skipped += 1
                continue
            try:
                docs.append(load_policy_file(path))
            except Exception as exc:
                report.skipped += 1
                report.errors.append(f"{path.name}: {exc}")
    else:
        report.errors.append(f"policy dir not found: {policy_dir}")

    catalog = root / "product" / "catalog.jsonl"
    if catalog.is_file():
        with catalog.open(encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    docs.append(load_product_record(json.loads(line)))
                except Exception as exc:
                    report.skipped += 1
                    report.errors.append(f"catalog.jsonl:{line_no}: {exc}")
    else:
        report.errors.append(f"catalog not found: {catalog}")

    for doc in docs:
        if doc.type == "product":
            # 商品规格短文档整条入库：价格/库存/链接号与商品绑定在同一chunk，
            # 避免块边界截断导致生成阶段跨商品混用数字
            chunks = [
                KBChunk(
                    chunk_id=f"{doc.doc_id}#1",
                    doc_id=doc.doc_id,
                    type=doc.type,
                    platform=doc.platform,
                    market=doc.market,
                    lang=doc.lang,
                    title=doc.title,
                    section="",
                    text=doc.text,
                    source_url=doc.source_url,
                    effective_date=doc.effective_date,
                    version=doc.version,
                )
            ]
        else:
            chunks = chunk_doc(doc)
        if not chunks:
            report.skipped += 1
            report.errors.append(f"{doc.doc_id}: empty document")
            continue
        try:
            vectors = embedder.embed_documents([chunk.text for chunk in chunks])
            store.upsert_doc(doc.doc_id, chunks, vectors)
        except Exception as exc:
            report.skipped += 1
            report.errors.append(f"{doc.doc_id}: {exc}")
            continue
        report.docs += 1
        report.chunks += len(chunks)

    return report