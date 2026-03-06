from __future__ import annotations

import json
from typing import Generator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.api.deps import ensure_guardian_owns_child
from app.models import (
    ChatMessageRequest,
    CreateChatSessionRequest,
    CreateChatSessionResponse,
    SessionPrincipal,
)
from app.security import require_roles
from app.services.chat import create_session, process_chat_message
from app.store import store

router = APIRouter(prefix="/v1/chat", tags=["chat"])


def _assert_session_access(principal: SessionPrincipal, session_id: str) -> None:
    session = store.get_chat_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    if principal.role == "guardian":
        ensure_guardian_owns_child(principal, session.child_id)
    elif principal.role == "child" and principal.subject_id != session.child_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Child cannot access another child's session")


def _sse_event(event_type: str, payload: dict) -> str:
    return f"event: {event_type}\ndata: {json.dumps(payload)}\n\n"


@router.post("/sessions", response_model=CreateChatSessionResponse)
def create_chat_session(
    payload: CreateChatSessionRequest,
    principal: SessionPrincipal = Depends(require_roles("guardian", "child", "clinician")),
) -> CreateChatSessionResponse:
    if principal.role == "guardian":
        ensure_guardian_owns_child(principal, payload.child_id)
    elif principal.role == "child" and principal.subject_id != payload.child_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Child can only create own sessions")

    session = create_session(principal, payload)
    return CreateChatSessionResponse(session=session)


@router.post("/messages")
def stream_chat_messages(
    payload: ChatMessageRequest,
    principal: SessionPrincipal = Depends(require_roles("guardian", "child", "clinician")),
) -> StreamingResponse:
    _assert_session_access(principal, payload.session_id)

    def event_stream() -> Generator[str, None, None]:
        try:
            decision, response_text, escalation = process_chat_message(
                principal=principal,
                session_id=payload.session_id,
                text=payload.text,
                voice_transcript_id=payload.voice_transcript_id,
            )
        except ValueError as exc:
            yield _sse_event("error", {"detail": str(exc)})
            return

        for token in response_text.split():
            yield _sse_event("token", {"value": token})

        yield _sse_event("safety_notice", decision.model_dump(mode="json"))

        if escalation is not None:
            yield _sse_event("escalation_event", escalation.model_dump(mode="json"))

        yield _sse_event("final_message", {"text": response_text})

    return StreamingResponse(event_stream(), media_type="text/event-stream", status_code=status.HTTP_200_OK)
