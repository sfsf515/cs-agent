from fastapi import APIRouter, Depends, HTTPException

from app.schemas.ticket import Ticket, TicketCreate, TicketTransition
from app.services import ticket_service
from app.services.auth import current_user

router = APIRouter(prefix="/tickets", tags=["tickets"], dependencies=[Depends(current_user)])


@router.get("", response_model=list[Ticket])
def list_tickets(state: str | None = None, priority: str | None = None) -> list[Ticket]:
    return ticket_service.list_tickets(state=state, priority=priority)


@router.get("/{ticket_id}", response_model=Ticket)
def get_ticket(ticket_id: str) -> Ticket:
    ticket = ticket_service.get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="ticket not found")
    return ticket


@router.post("", response_model=Ticket, status_code=201)
def create_ticket(payload: TicketCreate) -> Ticket:
    return ticket_service.create_ticket(
        session_id=payload.session_id,
        intent=payload.intent,
        summary=payload.summary,
        order_id=payload.order_id,
        sentiment=payload.sentiment,
        priority=payload.priority,
        citations=payload.citations,
    )


@router.post("/transition", response_model=Ticket)
def transition_ticket(payload: TicketTransition) -> Ticket:
    try:
        return ticket_service.transition(payload.ticket_id, payload.to_state, payload.note)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc