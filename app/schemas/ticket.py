from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TicketState = Literal[
    "new", "triaged", "in_progress", "waiting_customer", "resolved", "closed"
]
Priority = Literal["P0", "P1", "P2", "P3"]
Sentiment = Literal["positive", "neutral", "negative"]

ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "new": ("triaged", "closed"),
    "triaged": ("in_progress", "waiting_customer", "closed"),
    "in_progress": ("waiting_customer", "resolved", "closed"),
    "waiting_customer": ("in_progress", "resolved", "closed"),
    "resolved": ("closed", "in_progress"),
    "closed": (),
}

SLA_HOURS: dict[str, int] = {"P0": 2, "P1": 8, "P2": 24, "P3": 72}


class Ticket(BaseModel):
    id: str
    session_id: str
    order_id: str | None = None
    intent: str
    sentiment: Sentiment = "neutral"
    priority: Priority = "P2"
    state: TicketState = "new"
    summary: str = ""
    citations: list[str] = Field(default_factory=list)
    assignee: str | None = None
    sla_due_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class TicketCreate(BaseModel):
    session_id: str
    intent: str
    summary: str
    order_id: str | None = None
    sentiment: Sentiment = "neutral"
    priority: Priority = "P2"
    citations: list[str] = Field(default_factory=list)


class TicketTransition(BaseModel):
    ticket_id: str
    to_state: TicketState
    note: str = ""


def can_transition(current: str, target: str) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, ())