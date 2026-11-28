"""zh/en language detection.

Same CJK-ratio rule as the Flink project's LanguageDetector, so both projects
behave consistently on mixed input such as "这件T恤有XL吗".
"""

import re

CJK_RE = re.compile(r"[一-鿿]")
LATIN_RE = re.compile(r"[A-Za-z]")

ZH = "zh"
EN = "en"
MIXED = "mixed"
UNKNOWN = "unknown"

SUPPORTED = (ZH, EN)


def detect(text: str) -> str:
    text = text or ""
    cjk = len(CJK_RE.findall(text))
    latin = len(LATIN_RE.findall(text))
    if cjk == 0 and latin == 0:
        return UNKNOWN
    ratio = cjk / (cjk + latin)
    if ratio >= 0.25:
        return ZH if latin == 0 else MIXED
    return EN


def resolve(text: str, mode: str = "AUTO") -> str:
    """Resolve to a prompt language. Mixed text resolves to zh by design."""
    mode = (mode or "AUTO").upper()
    if mode == ZH.upper():
        return ZH
    if mode == EN.upper():
        return EN
    lang = detect(text)
    return ZH if lang in (UNKNOWN, MIXED) else lang