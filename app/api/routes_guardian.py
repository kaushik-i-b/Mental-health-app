from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query

from app.models import GuardianDigest, SessionPrincipal
from app.security import require_roles
from app.services.audit import record_audit
from app.store import store

router = APIRouter(prefix="/v1/guardian", tags=["guardian"])


@router.get("/activity", response_model=GuardianDigest)
def guardian_activity(
    on_date: date | None = Query(default=None, alias="date"),
    principal: SessionPrincipal = Depends(require_roles("guardian")),
) -> GuardianDigest:
    target_date = on_date or date.today()

    children = store.get_guardian_children(principal.subject_id)
    total_sessions = 0
    flagged_events = 0

    for child in children:
        sessions = store.list_sessions_for_child(child.id, target_date)
        total_sessions += len(sessions)

        escalations = store.list_escalations_for_child(child.id, target_date)
        flagged_events += len([e for e in escalations if e.level in ("L2", "L3")])

    recommendations: list[str] = []
    if flagged_events:
        recommendations.append("Review flagged chats with your clinician team today.")
        recommendations.append("Use the child safety plan and confirm trusted-adult check-ins.")
    elif total_sessions:
        recommendations.append("Continue routine emotional check-ins and positive reinforcement.")
    else:
        recommendations.append("No activity today. Encourage a short wellbeing check-in conversation.")

    digest = GuardianDigest(
        guardian_id=principal.subject_id,
        date=target_date,
        total_sessions=total_sessions,
        flagged_events=flagged_events,
        follow_up_recommendations=recommendations,
    )

    record_audit(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        action="guardian_digest_read",
        resource_type="guardian_digest",
        resource_id=f"{principal.subject_id}:{target_date.isoformat()}",
        phi_touched=True,
        metadata={"total_sessions": total_sessions, "flagged_events": flagged_events},
    )

    return digest
