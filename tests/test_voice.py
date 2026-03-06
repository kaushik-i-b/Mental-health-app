from __future__ import annotations

from fastapi.testclient import TestClient


def test_voice_transcribe_and_synthesize_roundtrip(
    client: TestClient,
    guardian_auth: dict[str, str],
) -> None:
    transcribe = client.post(
        "/v1/voice/transcribe",
        headers=guardian_auth,
        files={"audio": ("sample.wav", b"RIFF....fake-bytes" * 16, "audio/wav")},
        data={"language_hint": "en", "transcript_override": "I feel anxious"},
    )
    assert transcribe.status_code == 200
    transcript = transcribe.json()
    assert transcript["text"] == "I feel anxious"
    assert transcript["language"] == "en"

    synth = client.post(
        "/v1/voice/synthesize",
        headers=guardian_auth,
        json={"text": "Take a deep breath", "language": "en", "voice_profile": "kid_safe_en_v1"},
    )
    assert synth.status_code == 200
    artifact = synth.json()
    assert artifact["signed_url"].startswith("/v1/voice/artifacts/")

    artifact_response = client.get(artifact["signed_url"], headers=guardian_auth)
    assert artifact_response.status_code == 200
    assert "SYNTH_AUDIO_PLACEHOLDER" in artifact_response.text
