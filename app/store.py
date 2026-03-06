from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone
from threading import RLock
from typing import Iterable

from app.models import (
    AuditEntry,
    ChatMessageRecord,
    ChatSession,
    ChildProfile,
    ConsentRecord,
    EscalationTicket,
    GuardianAccount,
    SessionPrincipal,
    SpeechArtifact,
    TranscriptResult,
)


class InMemoryStore:
    def __init__(self) -> None:
        self._lock = RLock()
        self.guardians: dict[str, GuardianAccount] = {}
        self.guardian_password_hashes: dict[str, str] = {}
        self.guardian_children: dict[str, list[str]] = defaultdict(list)

        self.children: dict[str, ChildProfile] = {}
        self.consents: dict[str, list[ConsentRecord]] = defaultdict(list)

        self.chat_sessions: dict[str, ChatSession] = {}
        self.chat_messages: dict[str, list[ChatMessageRecord]] = defaultdict(list)

        self.transcripts: dict[str, TranscriptResult] = {}
        self.speech_artifacts: dict[str, SpeechArtifact] = {}

        self.escalations: dict[str, EscalationTicket] = {}
        self.session_tokens: dict[str, SessionPrincipal] = {}

        self.audit_entries: list[AuditEntry] = []
        self.audit_last_hash: str = "GENESIS"

    def reset(self) -> None:
        with self._lock:
            self.guardians.clear()
            self.guardian_password_hashes.clear()
            self.guardian_children.clear()
            self.children.clear()
            self.consents.clear()
            self.chat_sessions.clear()
            self.chat_messages.clear()
            self.transcripts.clear()
            self.speech_artifacts.clear()
            self.escalations.clear()
            self.session_tokens.clear()
            self.audit_entries.clear()
            self.audit_last_hash = "GENESIS"

    def create_guardian(self, guardian: GuardianAccount, password_hash: str) -> None:
        with self._lock:
            self.guardians[guardian.id] = guardian
            self.guardian_password_hashes[guardian.id] = password_hash

    def get_guardian(self, guardian_id: str) -> GuardianAccount | None:
        return self.guardians.get(guardian_id)

    def set_session_token(self, token: str, principal: SessionPrincipal) -> None:
        with self._lock:
            self.session_tokens[token] = principal

    def resolve_session_token(self, token: str) -> SessionPrincipal | None:
        return self.session_tokens.get(token)

    def create_child(self, child: ChildProfile, consent: ConsentRecord) -> None:
        with self._lock:
            self.children[child.id] = child
            self.guardian_children[child.guardian_id].append(child.id)
            self.consents[child.id].append(consent)

    def get_child(self, child_id: str) -> ChildProfile | None:
        return self.children.get(child_id)

    def get_guardian_children(self, guardian_id: str) -> list[ChildProfile]:
        child_ids = self.guardian_children.get(guardian_id, [])
        return [self.children[cid] for cid in child_ids if cid in self.children]

    def get_consents(self, child_id: str) -> list[ConsentRecord]:
        return list(self.consents.get(child_id, []))

    def get_active_consent(self, child_id: str) -> ConsentRecord | None:
        for consent in reversed(self.consents.get(child_id, [])):
            if consent.revoked_at is None:
                return consent
        return None

    def revoke_consent(self, child_id: str, reason: str, revoked_at: datetime) -> ConsentRecord | None:
        with self._lock:
            active = self.get_active_consent(child_id)
            if active is None:
                return None
            active.revoked_at = revoked_at
            active.revoke_reason = reason
            return active

    def create_chat_session(self, session: ChatSession) -> None:
        with self._lock:
            self.chat_sessions[session.id] = session

    def get_chat_session(self, session_id: str) -> ChatSession | None:
        return self.chat_sessions.get(session_id)

    def add_chat_message(self, message: ChatMessageRecord) -> None:
        with self._lock:
            self.chat_messages[message.session_id].append(message)

    def get_chat_messages(self, session_id: str) -> list[ChatMessageRecord]:
        return list(self.chat_messages.get(session_id, []))

    def save_transcript(self, transcript: TranscriptResult) -> None:
        with self._lock:
            self.transcripts[transcript.id] = transcript

    def get_transcript(self, transcript_id: str) -> TranscriptResult | None:
        return self.transcripts.get(transcript_id)

    def save_speech_artifact(self, artifact: SpeechArtifact) -> None:
        with self._lock:
            self.speech_artifacts[artifact.id] = artifact

    def get_speech_artifact(self, artifact_id: str) -> SpeechArtifact | None:
        return self.speech_artifacts.get(artifact_id)

    def create_escalation(self, ticket: EscalationTicket) -> None:
        with self._lock:
            self.escalations[ticket.id] = ticket

    def get_escalation(self, escalation_id: str) -> EscalationTicket | None:
        return self.escalations.get(escalation_id)

    def list_escalations_for_child(self, child_id: str, on_date: date | None = None) -> list[EscalationTicket]:
        items = [e for e in self.escalations.values() if e.child_id == child_id]
        if on_date is not None:
            items = [e for e in items if e.created_at.date() == on_date]
        return items

    def list_sessions_for_child(self, child_id: str, on_date: date | None = None) -> list[ChatSession]:
        items = [s for s in self.chat_sessions.values() if s.child_id == child_id]
        if on_date is not None:
            items = [s for s in items if s.created_at.date() == on_date]
        return items

    def append_audit_entry(self, entry: AuditEntry) -> None:
        with self._lock:
            self.audit_entries.append(entry)
            self.audit_last_hash = entry.entry_hash

    def iter_audit_entries(self) -> Iterable[AuditEntry]:
        return list(self.audit_entries)

    def purge_expired(self, now: datetime, transcript_cutoff: datetime) -> dict[str, int]:
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if transcript_cutoff.tzinfo is None:
            transcript_cutoff = transcript_cutoff.replace(tzinfo=timezone.utc)

        removed = {
            "sessions": 0,
            "messages": 0,
            "transcripts": 0,
            "speech_artifacts": 0,
        }

        with self._lock:
            expired_sessions = [sid for sid, sess in self.chat_sessions.items() if sess.retention_expiry <= now]
            for session_id in expired_sessions:
                removed["sessions"] += 1
                removed["messages"] += len(self.chat_messages.get(session_id, []))
                self.chat_sessions.pop(session_id, None)
                self.chat_messages.pop(session_id, None)

            expired_transcripts = [
                tid for tid, tr in self.transcripts.items() if tr.created_at <= transcript_cutoff
            ]
            for transcript_id in expired_transcripts:
                self.transcripts.pop(transcript_id, None)
                removed["transcripts"] += 1

            expired_artifacts = [aid for aid, art in self.speech_artifacts.items() if art.expires_at <= now]
            for artifact_id in expired_artifacts:
                self.speech_artifacts.pop(artifact_id, None)
                removed["speech_artifacts"] += 1

        return removed


store = InMemoryStore()
