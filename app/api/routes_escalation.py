from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import ensure_guardian_owns_child
from app.models import CreateEscalationRequest, EscalationTicket, SessionPrincipal
from app.security import require_roles
from app.services.escalation import create_escalation_ticket

router = APIRouter(prefix="/v1/escalations", tags=["escalations"])


@router.post("", response_model=EscalationTicket)
def create_escalation(
    payload: CreateEscalationRequest,
    principal: SessionPrincipal = Depends(require_roles("guardian", "clinician", "ops_admin")),
) -> EscalationTicket:
    if principal.role == "guardian":
        ensure_guardian_owns_child(principal, payload.child_id)

    if payload.level == "L0":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Escalation level must be L1-L3")

    return create_escalation_ticket(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        child_id=payload.child_id,
        level=payload.level,
        reason=payload.reason,
        session_id=payload.session_id,
    )
