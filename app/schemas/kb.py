from typing import Literal

from pydantic import BaseModel, Field

KBDocType = Literal["product", "policy", "faq", "ticket"]


class KBDoc(BaseModel):
    doc_id: str
    type: KBDocType
    platform: str = "internal"
    market: str = "US"
    lang: Literal["zh", "en"]
    title: str
    source_url: str | None = None
    effective_date: str | None = None
    version: str = ""
    text: str


class KBChunk(BaseModel):
    chunk_id: str
    doc_id: str
    type: KBDocType
    platform: str
    market: str
    lang: Literal["zh", "en"]
    title: str
    section: str = ""
    text: str
    source_url: str | None = None
    effective_date: str | None = None
    version: str = ""


class KBHit(BaseModel):
    chunk: KBChunk
    score: float
    source: Literal["vector", "bm25", "hybrid"] = "hybrid"


class IngestReport(BaseModel):
    docs: int = 0
    chunks: int = 0
    skipped: int = 0
    errors: list[str] = Field(default_factory=list)