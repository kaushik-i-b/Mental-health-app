from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.config import settings
from app.models import (
    ChatMessageRecord,
    ChatSession,
    CreateChatSessionRequest,
    EscalationTrigger,
    SafetyDecision,
    SessionPrincipal,
)
from app.services.audit import record_audit
from app.services.escalation import create_escalation_ticket
from app.services.safety import run_safety_pipeline
from app.store import store


def create_session(principal: SessionPrincipal, request: CreateChatSessionRequest) -> ChatSession:
    retention_expiry = datetime.now(timezone.utc) + timedelta(days=settings.retention_days)
    session = ChatSession(
        child_id=request.child_id,
        language=request.language,
        mode=request.mode,
        safety_level=settings.safety_level,  # type: ignore[arg-type]
        retention_expiry=retention_expiry,
    )
    store.create_chat_session(session)
    record_audit(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        action="create_chat_session",
        resource_type="chat_session",
        resource_id=session.id,
        phi_touched=True,
        metadata={"child_id": session.child_id, "language": session.language},
    )
    return session


def process_chat_message(
    *,
    principal: SessionPrincipal,
    session_id: str,
    text: str,
    voice_transcript_id: str | None,
) -> tuple[SafetyDecision, str, EscalationTrigger | None]:
    session = store.get_chat_session(session_id)
    if session is None:
        raise ValueError("Chat session not found")

    combined_text = text.strip()
    if voice_transcript_id:
        transcript = store.get_transcript(voice_transcript_id)
        if transcript is not None and transcript.text.strip():
            combined_text = f"{combined_text}\n{transcript.text.strip()}".strip()

    user_msg = ChatMessageRecord(
        session_id=session.id,
        actor_role=principal.role,
        text=combined_text,
    )
    store.add_chat_message(user_msg)

    safety_outcome = run_safety_pipeline(combined_text, session.language)
    session.risk_state = safety_outcome.decision.risk_level

    escalation_trigger: EscalationTrigger | None = None
    if safety_outcome.decision.risk_level in ("L2", "L3"):
        ticket = create_escalation_ticket(
            actor_id=principal.subject_id,
            actor_role=principal.role,
            child_id=session.child_id,
            level=safety_outcome.decision.risk_level,
            reason=safety_outcome.decision.reason,
            session_id=session.id,
        )
        escalation_trigger = EscalationTrigger(
            level=safety_outcome.decision.risk_level,
            reason=safety_outcome.decision.reason,
            notified_guardian=True,
            hotline_ticket_id=ticket.id if safety_outcome.decision.risk_level == "L3" else None,
        )

    assistant_msg = ChatMessageRecord(
        session_id=session.id,
        actor_role="ops_admin",
        text=safety_outcome.response_text,
        safety_decision=safety_outcome.decision,
    )
    store.add_chat_message(assistant_msg)

    record_audit(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        action="chat_message",
        resource_type="chat_session",
        resource_id=session.id,
        phi_touched=True,
        metadata={
            "message_id": user_msg.id,
            "risk": safety_outcome.decision.risk_level,
            "escalated": escalation_trigger is not None,
        },
    )

    return safety_outcome.decision, safety_outcome.response_text, escalation_trigger
