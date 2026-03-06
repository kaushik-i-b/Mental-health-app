from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.models import ChatSession, SpeechArtifact, TranscriptResult
from app.services.retention import purge_expired_data
from app.store import store


def test_retention_purge_removes_expired_records() -> None:
    now = datetime.now(timezone.utc)

    session = ChatSession(
        child_id="c_test",
        language="en",
        retention_expiry=now - timedelta(minutes=1),
    )
    store.create_chat_session(session)

    transcript = TranscriptResult(
        text="old transcript",
        confidence=0.8,
        language="en",
        created_at=now - timedelta(days=31),
    )
    store.save_transcript(transcript)

    artifact = SpeechArtifact(
        language="en",
        voice_profile="kid_safe_en_v1",
        expires_at=now - timedelta(seconds=1),
        signed_url="/v1/voice/artifacts/expired",
    )
    store.save_speech_artifact(artifact)

    removed = purge_expired_data(now=now)
    assert removed["sessions"] == 1
    assert removed["transcripts"] == 1
    assert removed["speech_artifacts"] == 1
