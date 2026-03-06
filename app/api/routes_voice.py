from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import PlainTextResponse

from app.models import SessionPrincipal, SpeechArtifact, TranscriptResult, VoiceSynthesisRequest
from app.security import require_roles
from app.services.voice import synthesize_speech, transcribe_audio, validate_signed_artifact_url
from app.store import store

router = APIRouter(prefix="/v1/voice", tags=["voice"])


@router.post("/transcribe", response_model=TranscriptResult)
async def transcribe(
    audio: UploadFile = File(...),
    language_hint: str | None = Form(default=None),
    transcript_override: str | None = Form(default=None),
    principal: SessionPrincipal = Depends(require_roles("guardian", "child", "clinician")),
) -> TranscriptResult:
    raw = await audio.read()
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Audio payload is empty")

    return transcribe_audio(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        audio_bytes=raw,
        language_hint=language_hint,
        transcript_override=transcript_override,
    )


@router.post("/synthesize", response_model=SpeechArtifact)
def synthesize(
    payload: VoiceSynthesisRequest,
    principal: SessionPrincipal = Depends(require_roles("guardian", "child", "clinician")),
) -> SpeechArtifact:
    return synthesize_speech(
        actor_id=principal.subject_id,
        actor_role=principal.role,
        text=payload.text,
        language=payload.language,
        voice_profile=payload.voice_profile,
    )


@router.get("/artifacts/{artifact_id}")
def get_speech_artifact(
    artifact_id: str,
    exp: int = Query(...),
    sig: str = Query(...),
    principal: SessionPrincipal = Depends(require_roles("guardian", "child", "clinician", "ops_admin")),
) -> PlainTextResponse:
    artifact = store.get_speech_artifact(artifact_id)
    if artifact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found")

    if artifact.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_410_GONE, detail="Artifact expired")

    if not validate_signed_artifact_url(artifact_id=artifact_id, exp=exp, sig=sig):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid artifact signature")

    # In production this would return binary audio bytes from object storage.
    return PlainTextResponse(
        content=f"SYNTH_AUDIO_PLACEHOLDER:{artifact.voice_profile}:{artifact.language}",
        media_type="audio/wav",
    )
