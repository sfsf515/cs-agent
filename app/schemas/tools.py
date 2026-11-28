from typing import Any, Literal

from pydantic import BaseModel, Field

SourceType = Literal["product", "policy", "order", "ticket", "human"]


class ToolSpec(BaseModel):
    name: str
    description: str
    params_schema: dict[str, Any]
    source_types: list[SourceType] = Field(default_factory=list)
    write: bool = False
    market_scope: list[str] = Field(default_factory=lambda: ["*"])


class ToolResult(BaseModel):
    ok: bool = True
    data: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    citations: list[str] = Field(default_factory=list)


class ProductItem(BaseModel):
    sku: str
    title: str
    aliases: list[str] = Field(default_factory=list)
    category: str = ""
    color: str = ""
    price: float | None = None
    currency: str = "USD"
    stock: int | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    link_no: str | None = None