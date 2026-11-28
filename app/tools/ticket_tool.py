"""Ticket tools backed by app.services.ticket_service."""

from __future__ import annotations

from app.schemas.tools import ToolResult, ToolSpec

TOOLS = [
    ToolSpec(
        name="create_ticket",
        description="为当前会话创建售后工单，记录意图、优先级与摘要",
        params_schema={
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "intent": {"type": "string"},
                "summary": {"type": "string"},
                "order_id": {"type": "string"},
                "priority": {"type": "string"},
            },
            "required": ["session_id", "intent", "summary"],
        },
        source_types=["ticket"],
    ),
    ToolSpec(
        name="handoff_human",
        description="把会话转交人工客服，同时创建工单",
        params_schema={
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "reason": {"type": "string"},
                "summary": {"type": "string"},
            },
            "required": ["session_id", "reason", "summary"],
        },
        source_types=["human", "ticket"],
    ),
]


def create_ticket(
    session_id: str,
    intent: str,
    summary: str,
    order_id: str | None = None,
    priority: str = "P2",
) -> ToolResult:
    from app.services.ticket_service import create_ticket as _create

    ticket = _create(
        session_id=session_id,
        intent=intent,
        summary=summary,
        order_id=order_id,
        priority=priority,  # type: ignore[arg-type]
    )
    return ToolResult(ok=True, data={"ticket_id": ticket.id, "state": ticket.state})


def handoff_human(session_id: str, reason: str, summary: str) -> ToolResult:
    from app.services.ticket_service import create_ticket as _create

    ticket = _create(
        session_id=session_id,
        intent="complaint",
        summary=f"{reason} | {summary}",
        priority="P1",
    )
    return ToolResult(
        ok=True,
        data={"ticket_id": ticket.id, "reason": reason, "state": ticket.state},
    )


HANDLERS = {"create_ticket": create_ticket, "handoff_human": handoff_human}