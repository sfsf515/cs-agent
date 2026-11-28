"""Ticket persistence and state machine (sqlite3, no ORM).

Ticket rows are small and the query set is fixed, so a thin repository beats
dragging in an ORM for the MVP.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from app.core.config import get_settings
from app.schemas.ticket import ALLOWED_TRANSITIONS, SLA_HOURS, Ticket, can_transition

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    order_id TEXT,
    intent TEXT NOT NULL,
    sentiment TEXT NOT NULL DEFAULT 'neutral',
    priority TEXT NOT NULL DEFAULT 'P2',
    state TEXT NOT NULL DEFAULT 'new',
    summary TEXT NOT NULL DEFAULT '',
    citations TEXT NOT NULL DEFAULT '[]',
    assignee TEXT,
    sla_due_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tickets_state ON tickets(state);
"""


def _db_path() -> Path:
    path = get_settings().data_dir / "app.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _next_id(conn: sqlite3.Connection) -> str:
    today = datetime.now().strftime("%Y%m%d")
    prefix = f"T-{today}-"
    row = conn.execute(
        "SELECT id FROM tickets WHERE id LIKE ? ORDER BY id DESC LIMIT 1", (prefix + "%",)
    ).fetchone()
    seq = int(row["id"].rsplit("-", 1)[1]) + 1 if row else 1
    return f"{prefix}{seq:04d}"


def _row_to_ticket(row: sqlite3.Row) -> Ticket:
    import json

    return Ticket(
        id=row["id"],
        session_id=row["session_id"],
        order_id=row["order_id"],
        intent=row["intent"],
        sentiment=row["sentiment"],
        priority=row["priority"],
        state=row["state"],
        summary=row["summary"],
        citations=json.loads(row["citations"] or "[]"),
        assignee=row["assignee"],
        sla_due_at=datetime.fromisoformat(row["sla_due_at"]) if row["sla_due_at"] else None,
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
    )


def create_ticket(
    session_id: str,
    intent: str,
    summary: str,
    order_id: str | None = None,
    sentiment: str = "neutral",
    priority: str = "P2",
    citations: list[str] | None = None,
) -> Ticket:
    import json

    now = datetime.now()
    sla_due = now + timedelta(hours=SLA_HOURS.get(priority, 24))
    with _conn() as conn:
        ticket_id = _next_id(conn)
        conn.execute(
            "INSERT INTO tickets (id, session_id, order_id, intent, sentiment, priority, state,"
            " summary, citations, sla_due_at, created_at, updated_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                ticket_id,
                session_id,
                order_id,
                intent,
                sentiment,
                priority,
                "new",
                summary,
                json.dumps(citations or [], ensure_ascii=False),
                sla_due.isoformat(timespec="seconds"),
                now.isoformat(timespec="seconds"),
                now.isoformat(timespec="seconds"),
            ),
        )
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return _row_to_ticket(row)


def get_ticket(ticket_id: str) -> Ticket | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return _row_to_ticket(row) if row else None


def list_tickets(state: str | None = None, priority: str | None = None) -> list[Ticket]:
    sql = "SELECT * FROM tickets WHERE 1=1"
    params: list[str] = []
    if state:
        sql += " AND state = ?"
        params.append(state)
    if priority:
        sql += " AND priority = ?"
        params.append(priority)
    sql += " ORDER BY created_at DESC LIMIT 200"
    with _conn() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [_row_to_ticket(r) for r in rows]


def transition(ticket_id: str, to_state: str, note: str = "") -> Ticket:
    ticket = get_ticket(ticket_id)
    if ticket is None:
        raise KeyError(f"ticket not found: {ticket_id}")
    if not can_transition(ticket.state, to_state):
        raise ValueError(
            f"illegal transition {ticket.state} -> {to_state}; allowed: "
            f"{ALLOWED_TRANSITIONS.get(ticket.state, ())}"
        )
    summary = ticket.summary if not note else f"{ticket.summary}\n{note}".strip()
    with _conn() as conn:
        conn.execute(
            "UPDATE tickets SET state = ?, summary = ?, updated_at = ? WHERE id = ?",
            (to_state, summary, datetime.now().isoformat(timespec="seconds"), ticket_id),
        )
    result = get_ticket(ticket_id)
    assert result is not None
    return result


def set_sentiment(ticket_id: str, sentiment: str) -> Ticket:
    with _conn() as conn:
        conn.execute(
            "UPDATE tickets SET sentiment = ?, updated_at = ? WHERE id = ?",
            (sentiment, datetime.now().isoformat(timespec="seconds"), ticket_id),
        )
    result = get_ticket(ticket_id)
    assert result is not None
    return result