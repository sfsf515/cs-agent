import asyncio
import json

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from app.agent.graph import resume_turn, run_turn
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    PendingApproval,
    ResumeRequest,
)

router = APIRouter(prefix="/chat", tags=["chat"])


def _attach_approval(response: ChatResponse, session_id: str, approval: dict | None) -> ChatResponse:
    if approval:
        response.pending_approval = PendingApproval(
            session_id=session_id,
            tool_name=str(approval.get("tool_name") or ""),
            arguments=approval.get("arguments") or {},
            reason=str(approval.get("reason") or ""),
        )
    return response


@router.post("", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    response, approval = run_turn(
        req.session_id,
        req.message,
        lang=req.lang,
        platform=req.platform,
        market=req.market,
    )
    return _attach_approval(response, req.session_id, approval)


@router.post("/resume", response_model=ChatResponse)
def resume(req: ResumeRequest) -> ChatResponse:
    try:
        response, approval = resume_turn(req.session_id, req.approved, req.note)
    except Exception as exc:  # no thread / no pending interrupt
        raise HTTPException(status_code=409, detail=f"cannot resume: {exc}") from exc
    return _attach_approval(response, req.session_id, approval)


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    """Server-sent events.

    The graph turn is executed first, then the finished reply is replayed as
    token events. Real model token streaming is a follow-up; the event contract
    (token / citation / done) is already what the frontend consumes.
    """
    response, approval = await asyncio.to_thread(
        run_turn, req.session_id, req.message, lang=req.lang, platform=req.platform, market=req.market
    )
    _attach_approval(response, req.session_id, approval)

    async def event_gen():
        meta = {
            "session_id": response.session_id,
            "intent": response.intent,
            "lang": response.lang,
            "needs_clarification": response.needs_clarification,
        }
        yield {"event": "meta", "data": json.dumps(meta, ensure_ascii=False)}
        text = response.reply
        for start in range(0, len(text), 12):
            yield {"event": "token", "data": text[start : start + 12]}
            await asyncio.sleep(0.008)
        for citation in response.citations:
            yield {"event": "citation", "data": citation.model_dump_json()}
        yield {"event": "done", "data": response.model_dump_json()}

    return EventSourceResponse(event_gen())