from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


RiskLevel = Literal["L0", "L1", "L2", "L3"]
SafetyLevel = Literal["conservative", "balanced", "flexible"]
Role = Literal["child", "guardian", "clinician", "ops_admin"]
Language = Literal["en", "es", "hi"]


class GuardianAccount(BaseModel):
    id: str = Field(default_factory=lambda: f"g_{uuid4().hex}")
    email: str
    phone: str
    created_at: datetime = Field(default_factory=utcnow)
    mfa_enabled: bool = True


class MfaChallenge(BaseModel):
    challenge_id: str = Field(default_factory=lambda: f"mfa_{uuid4().hex}")
    channel: Literal["sms", "email"] = "sms"
    expires_at: datetime


class RegisterGuardianRequest(BaseModel):
    email: str
    phone: str
    password: str


class RegisterGuardianResponse(BaseModel):
    guardian_account: GuardianAccount
    mfa_challenge: MfaChallenge
    session_token: str


class SessionPrincipal(BaseModel):
    subject_id: str
    role: Role
    issued_at: datetime = Field(default_factory=utcnow)


class ChildProfile(BaseModel):
    id: str = Field(default_factory=lambda: f"c_{uuid4().hex}")
    guardian_id: str
    display_name: str
    age: int
    preferred_languages: list[Language]
    mode: Literal["kid"] = "kid"
    created_at: datetime = Field(default_factory=utcnow)


class ConsentRecord(BaseModel):
    id: str = Field(default_factory=lambda: f"cons_{uuid4().hex}")
    child_id: str
    guardian_id: str
    policy_version: str
    signature_hash: str
    granted_at: datetime = Field(default_factory=utcnow)
    revoked_at: datetime | None = None
    revoke_reason: str | None = None


class CreateChildProfileRequest(BaseModel):
    display_name: str
    age: int = Field(ge=8, le=12)
    preferred_languages: list[Language] = Field(min_length=1)
    policy_version: str = "coppa-hipaa-v1"


class CreateChildProfileResponse(BaseModel):
    child_profile: ChildProfile
    consent_record: ConsentRecord


class RevokeConsentRequest(BaseModel):
    child_id: str
    reason: str = "guardian_requested"


class IssueChildSessionRequest(BaseModel):
    child_id: str


class IssueChildSessionResponse(BaseModel):
    child_id: str
    session_token: str


class ChatSession(BaseModel):
    id: str = Field(default_factory=lambda: f"s_{uuid4().hex}")
    child_id: str
    language: Language
    mode: Literal["kid"] = "kid"
    risk_state: RiskLevel = "L0"
    safety_level: SafetyLevel = "conservative"
    retention_expiry: datetime
    created_at: datetime = Field(default_factory=utcnow)


class CreateChatSessionRequest(BaseModel):
    child_id: str
    language: Language
    mode: Literal["kid"] = "kid"


class CreateChatSessionResponse(BaseModel):
    session: ChatSession


class SafetyDecision(BaseModel):
    stage1_hits: list[str] = Field(default_factory=list)
    classifier_labels: list[str] = Field(default_factory=list)
    allowed: bool
    risk_level: RiskLevel
    reason: str


class EscalationTrigger(BaseModel):
    level: RiskLevel
    reason: str
    notified_guardian: bool
    hotline_ticket_id: str | None = None


class ChatMessageRequest(BaseModel):
    session_id: str
    text: str = Field(min_length=1)
    voice_transcript_id: str | None = None


class ChatMessageRecord(BaseModel):
    id: str = Field(default_factory=lambda: f"msg_{uuid4().hex}")
    session_id: str
    actor_role: Role
    text: str
    created_at: datetime = Field(default_factory=utcnow)
    safety_decision: SafetyDecision | None = None


class TranscriptResult(BaseModel):
    id: str = Field(default_factory=lambda: f"tr_{uuid4().hex}")
    text: str
    confidence: float = Field(ge=0, le=1)
    language: Language
    created_at: datetime = Field(default_factory=utcnow)


class VoiceSynthesisRequest(BaseModel):
    text: str = Field(min_length=1)
    language: Language
    voice_profile: str


class SpeechArtifact(BaseModel):
    id: str = Field(default_factory=lambda: f"sp_{uuid4().hex}")
    language: Language
    voice_profile: str
    expires_at: datetime
    signed_url: str


class EscalationActionLog(BaseModel):
    actor: str
    action: str
    timestamp: datetime = Field(default_factory=utcnow)
    detail: str


class EscalationTicket(BaseModel):
    id: str = Field(default_factory=lambda: f"esc_{uuid4().hex}")
    child_id: str
    level: RiskLevel
    reason: str
    session_id: str | None = None
    status: Literal["open", "acknowledged", "closed"] = "open"
    created_at: datetime = Field(default_factory=utcnow)
    actions: list[EscalationActionLog] = Field(default_factory=list)


class CreateEscalationRequest(BaseModel):
    child_id: str
    level: RiskLevel
    reason: str
    session_id: str | None = None


class GuardianDigest(BaseModel):
    guardian_id: str
    date: date
    total_sessions: int
    flagged_events: int
    follow_up_recommendations: list[str]


class AuditEntry(BaseModel):
    id: str = Field(default_factory=lambda: f"aud_{uuid4().hex}")
    timestamp: datetime = Field(default_factory=utcnow)
    actor_id: str
    actor_role: Role
    action: str
    resource_type: str
    resource_id: str
    phi_touched: bool
    metadata: dict[str, Any] = Field(default_factory=dict)
    prev_hash: str
    entry_hash: str
