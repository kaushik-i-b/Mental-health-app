from __future__ import annotations

import hashlib
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status

from app.models import (
    ChildProfile,
    ConsentRecord,
    CreateChildProfileRequest,
    CreateChildProfileResponse,
    GuardianAccount,
    IssueChildSessionRequest,
    IssueChildSessionResponse,
    MfaChallenge,
    RegisterGuardianRequest,
    RegisterGuardianResponse,
    RevokeConsentRequest,
    SessionPrincipal,
    utcnow,
)
from app.security import hash_password, mint_session_token, require_roles
from app.services.audit import record_audit
from app.store import store

router = APIRouter(prefix="/v1/auth", tags=["auth"])


@router.post("/register-guardian", response_model=RegisterGuardianResponse)
def register_guardian(payload: RegisterGuardianRequest) -> RegisterGuardianResponse:
    guardian = GuardianAccount(email=payload.email, phone=payload.phone)
    password_hash = hash_password(payload.password)
    store.create_guardian(guardian, password_hash)

    principal = SessionPrincipal(subject_id=guardian.id, role="guardian")
    session_token = mint_session_token(principal)

    challenge = MfaChallenge(expires_at=utcnow() + timedelta(minutes=10))

    record_audit(
        actor_id=guardian.id,
        actor_role="guardian",
        action="register_guardian",
        resource_type="guardian",
        resource_id=guardian.id,
        phi_touched=False,
        metadata={"email": guardian.email, "phone": guardian.phone},
    )

    return RegisterGuardianResponse(
        guardian_account=guardian,
        mfa_challenge=challenge,
        session_token=session_token,
    )


@router.post("/create-child-profile", response_model=CreateChildProfileResponse)
def create_child_profile(
    payload: CreateChildProfileRequest,
    principal: SessionPrincipal = Depends(require_roles("guardian")),
) -> CreateChildProfileResponse:
    child = ChildProfile(
        guardian_id=principal.subject_id,
        display_name=payload.display_name,
        age=payload.age,
        preferred_languages=payload.preferred_languages,
    )

    signature_input = f"{principal.subject_id}:{child.id}:{payload.policy_version}:{utcnow().isoformat()}"
    consent = ConsentRecord(
        child_id=child.id,
        guardian_id=principal.subject_id,
        policy_version=payload.policy_version,
        signature_hash=hashlib.sha256(signature_input.encode("utf-8")).hexdigest(),
    )

    store.create_child(child, consent)

    record_audit(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        action="create_child_profile",
        resource_type="child_profile",
        resource_id=child.id,
        phi_touched=True,
        metadata={"age": child.age, "languages": child.preferred_languages},
    )

    record_audit(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        action="grant_consent",
        resource_type="consent_record",
        resource_id=consent.id,
        phi_touched=True,
        metadata={"policy_version": consent.policy_version, "child_id": child.id},
    )

    return CreateChildProfileResponse(child_profile=child, consent_record=consent)


@router.post("/revoke-consent", response_model=ConsentRecord)
def revoke_consent(
    payload: RevokeConsentRequest,
    principal: SessionPrincipal = Depends(require_roles("guardian")),
) -> ConsentRecord:
    child = store.get_child(payload.child_id)
    if child is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Child not found")
    if child.guardian_id != principal.subject_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Child profile belongs to another guardian")

    consent = store.revoke_consent(payload.child_id, payload.reason, utcnow())
    if consent is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No active consent found")

    record_audit(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        action="revoke_consent",
        resource_type="consent_record",
        resource_id=consent.id,
        phi_touched=True,
        metadata={"reason": payload.reason, "child_id": payload.child_id},
    )

    return consent


@router.post("/issue-child-session", response_model=IssueChildSessionResponse)
def issue_child_session(
    payload: IssueChildSessionRequest,
    principal: SessionPrincipal = Depends(require_roles("guardian")),
) -> IssueChildSessionResponse:
    child = store.get_child(payload.child_id)
    if child is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Child not found")
    if child.guardian_id != principal.subject_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Child profile belongs to another guardian")
    if store.get_active_consent(payload.child_id) is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Active consent required")

    child_principal = SessionPrincipal(subject_id=payload.child_id, role="child")
    token = mint_session_token(child_principal)
    record_audit(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        action="issue_child_session",
        resource_type="child_session",
        resource_id=payload.child_id,
        phi_touched=True,
        metadata={"child_id": payload.child_id},
    )
    return IssueChildSessionResponse(child_id=payload.child_id, session_token=token)
