import pytest

from app.schemas.ticket import ALLOWED_TRANSITIONS, SLA_HOURS, can_transition
from app.services import ticket_service


def test_terminal_state_has_no_transitions():
    assert ALLOWED_TRANSITIONS["closed"] == ()
    assert not can_transition("closed", "new")


def test_happy_path_transitions():
    path = ["new", "triaged", "in_progress", "resolved", "closed"]
    for current, target in zip(path, path[1:]):
        assert can_transition(current, target)


def test_illegal_transition_is_rejected():
    assert not can_transition("new", "resolved")
    assert not can_transition("new", "in_progress")


def test_sla_ordering():
    assert SLA_HOURS["P0"] < SLA_HOURS["P1"] < SLA_HOURS["P2"] < SLA_HOURS["P3"]


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(ticket_service, "_db_path", lambda: tmp_path / "app.db")
    return tmp_path


def test_create_and_transition(isolated_db):
    ticket = ticket_service.create_ticket(
        session_id="s1", intent="refund_return", summary="wants a refund", priority="P1"
    )
    assert ticket.state == "new"
    assert ticket.sla_due_at is not None

    moved = ticket_service.transition(ticket.id, "triaged", "ok")
    assert moved.state == "triaged"

    with pytest.raises(ValueError):
        ticket_service.transition(ticket.id, "resolved", "skip")


def test_list_filters(isolated_db):
    a = ticket_service.create_ticket(session_id="s1", intent="complaint", summary="x", priority="P0")
    ticket_service.create_ticket(session_id="s2", intent="refund_return", summary="y", priority="P3")
    only_p0 = ticket_service.list_tickets(priority="P0")
    assert [t.id for t in only_p0] == [a.id]