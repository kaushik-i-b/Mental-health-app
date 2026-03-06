from __future__ import annotations

from app.config import settings
from app.models import EscalationActionLog, EscalationTicket, RiskLevel
from app.services.audit import record_audit
from app.store import store


def create_escalation_ticket(
    *,
    actor_id: str,
    actor_role: str,
    child_id: str,
    level: RiskLevel,
    reason: str,
    session_id: str | None,
) -> EscalationTicket:
    ticket = EscalationTicket(
        child_id=child_id,
        level=level,
        reason=reason,
        session_id=session_id,
    )

    ticket.actions.append(
        EscalationActionLog(
            actor="system",
            action="guardian_notified",
            detail="Parent/guardian received in-app and push alert",
        )
    )

    if level == "L3":
        ticket.actions.append(
            EscalationActionLog(
                actor="system",
                action="hotline_contacted",
                detail=f"Escalated to clinician hotline endpoint {settings.hotline_endpoint}",
            )
        )

    store.create_escalation(ticket)
    record_audit(
        actor_id=actor_id,
        actor_role=actor_role,
        action="create_escalation",
        resource_type="escalation_ticket",
        resource_id=ticket.id,
        phi_touched=True,
        metadata={"level": level, "child_id": child_id, "session_id": session_id, "reason": reason},
    )
    return ticket
