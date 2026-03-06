from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.models import Language, SpeechArtifact, TranscriptResult
from app.services.audit import record_audit
from app.store import store


def _detect_language(text: str, language_hint: str | None) -> Language:
    if language_hint in {"en", "es", "hi"}:
        return language_hint  # type: ignore[return-value]

    lowered = text.lower()
    if any(token in lowered for token in ["hola", "gracias", "triste"]):
        return "es"
    if any(token in lowered for token in ["namaste", "udaas", "dhanyavaad"]):
        return "hi"
    return "en"


def transcribe_audio(
    *,
    actor_id: str,
    actor_role: str,
    audio_bytes: bytes,
    language_hint: str | None,
    transcript_override: str | None,
) -> TranscriptResult:
    text = (transcript_override or "").strip()
    if not text:
        text = "Audio received. Local transcription stub active."

    detected = _detect_language(text, language_hint)
    confidence = 0.85 if len(audio_bytes) > 128 else 0.42

    transcript = TranscriptResult(text=text, confidence=confidence, language=detected)
    store.save_transcript(transcript)

    record_audit(
        actor_id=actor_id,
        actor_role=actor_role,
        action="voice_transcribe",
        resource_type="transcript",
        resource_id=transcript.id,
        phi_touched=True,
        metadata={"language": detected, "confidence": confidence},
    )
    return transcript


def _sign_artifact(artifact_id: str, expires_at: datetime) -> str:
    payload = f"{artifact_id}:{int(expires_at.timestamp())}"
    return hmac.new(settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def synthesize_speech(
    *,
    actor_id: str,
    actor_role: str,
    text: str,
    language: Language,
    voice_profile: str,
) -> SpeechArtifact:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    tmp_artifact = SpeechArtifact(
        language=language,
        voice_profile=voice_profile,
        expires_at=expires_at,
        signed_url="",
    )
    signature = _sign_artifact(tmp_artifact.id, expires_at)
    tmp_artifact.signed_url = (
        f"/v1/voice/artifacts/{tmp_artifact.id}?exp={int(expires_at.timestamp())}&sig={signature}"
    )
    store.save_speech_artifact(tmp_artifact)

    record_audit(
        actor_id=actor_id,
        actor_role=actor_role,
        action="voice_synthesize",
        resource_type="speech_artifact",
        resource_id=tmp_artifact.id,
        phi_touched=True,
        metadata={"language": language, "voice_profile": voice_profile, "text_len": len(text)},
    )

    return tmp_artifact


def validate_signed_artifact_url(artifact_id: str, exp: int, sig: str) -> bool:
    now_ts = int(datetime.now(timezone.utc).timestamp())
    if exp < now_ts:
        return False
    payload = f"{artifact_id}:{exp}"
    expected = hmac.new(settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)
