"""Section-aware markdown chunker for the knowledge base."""

import re

from app.schemas.kb import KBDoc, KBChunk

_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
_SENT_SPLIT_RE = re.compile(r"(?<=[。！？!?；;])|(?<=[.!?])(?=\s)|\n+")
_CJK_RE = re.compile(r"[一-鿿]")
_WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\-]*")

MIN_UNITS = 300
MAX_UNITS = 500


def _count_units(text: str, lang: str) -> int:
    if lang == "en":
        return len(_WORD_RE.findall(text))
    return len(_CJK_RE.findall(text)) + len(_WORD_RE.findall(text))


def _split_sections(text: str) -> list[tuple[str, str]]:
    matches = list(_HEADING_RE.finditer(text))
    if not matches:
        return [("", text)]
    sections: list[tuple[str, str]] = []
    head = text[: matches[0].start()].strip()
    if head:
        sections.append(("", head))
    for idx, match in enumerate(matches):
        title = match.group(2).strip()
        body_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        body = text[match.end():body_end].strip()
        sections.append((title, body))
    return sections


def _hard_split(piece: str, lang: str, limit: int) -> list[str]:
    if _count_units(piece, lang) <= limit:
        return [piece]
    if lang == "en":
        words = piece.split()
        return [" ".join(words[i:i + limit]) for i in range(0, len(words), limit)]
    return [piece[i:i + limit] for i in range(0, len(piece), limit)]


def _pack(parts: list[str], lang: str, min_units: int, max_units: int) -> list[str]:
    pieces: list[str] = []
    i = 0
    while i < len(parts):
        cur = [parts[i]]
        units = _count_units(parts[i], lang)
        i += 1
        while i < len(parts) and units < min_units:
            nxt = units + _count_units(parts[i], lang)
            if nxt > max_units:
                break
            cur.append(parts[i])
            units = nxt
            i += 1
        pieces.append("\n".join(cur))
    while len(pieces) >= 2 and _count_units(pieces[-1], lang) < min_units:
        combined = _count_units(pieces[-2], lang) + _count_units(pieces[-1], lang)
        if combined > max_units:
            break
        pieces[-2] = pieces[-2] + "\n" + pieces.pop()
    return pieces


def chunk_doc(doc: KBDoc, *, min_units: int = MIN_UNITS, max_units: int = MAX_UNITS) -> list[KBChunk]:
    groups: list[tuple[list[str], list[str], int]] = []
    for section, body in _split_sections(doc.text or ""):
        if not body.strip():
            continue
        budget = max(min_units, max_units - _count_units(section, doc.lang))
        parts: list[str] = []
        for sentence in _SENT_SPLIT_RE.split(body):
            sentence = sentence.strip()
            if sentence:
                parts.extend(_hard_split(sentence, doc.lang, budget))
        for piece in _pack(parts, doc.lang, min_units, budget):
            text = f"{section}\n{piece}" if section else piece
            units = _count_units(text, doc.lang)
            if groups and groups[-1][2] < min_units and groups[-1][2] + units <= max_units:
                titles, texts, total = groups[-1]
                if section and section not in titles:
                    titles.append(section)
                texts.append(text)
                groups[-1] = (titles, texts, total + units)
            else:
                groups.append(([section] if section else [], [text], units))

    chunks: list[KBChunk] = [
        KBChunk(
            chunk_id=f"{doc.doc_id}#{index:03d}",
            doc_id=doc.doc_id,
            type=doc.type,
            platform=doc.platform,
            market=doc.market,
            lang=doc.lang,
            title=doc.title,
            section=" / ".join(titles),
            text="\n".join(texts).strip(),
            source_url=doc.source_url,
            effective_date=doc.effective_date,
            version=doc.version,
        )
        for index, (titles, texts, _units) in enumerate(groups)
    ]
    if not chunks and (doc.text or "").strip():
        chunks.append(
            KBChunk(
                chunk_id=f"{doc.doc_id}#000",
                doc_id=doc.doc_id,
                type=doc.type,
                platform=doc.platform,
                market=doc.market,
                lang=doc.lang,
                title=doc.title,
                section="",
                text=doc.text.strip(),
                source_url=doc.source_url,
                effective_date=doc.effective_date,
                version=doc.version,
            )
        )
    return chunks


def chunk_docs(docs: list[KBDoc]) -> list[KBChunk]:
    out: list[KBChunk] = []
    for doc in docs:
        out.extend(chunk_doc(doc))
    return out