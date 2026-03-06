from __future__ import annotations

from fastapi.testclient import TestClient


def test_revoked_consent_blocks_session_creation(
    client: TestClient,
    guardian_auth: dict[str, str],
    child_profile: dict,
) -> None:
    child_id = child_profile["child_profile"]["id"]

    revoke = client.post(
        "/v1/auth/revoke-consent",
        json={"child_id": child_id, "reason": "guardian_requested"},
        headers=guardian_auth,
    )
    assert revoke.status_code == 200

    response = client.post(
        "/v1/chat/sessions",
        json={"child_id": child_id, "language": "en", "mode": "kid"},
        headers=guardian_auth,
    )
    assert response.status_code == 403
    assert response.json()["code"] == "consent_required"


def test_revoked_consent_blocks_new_messages(
    client: TestClient,
    guardian_auth: dict[str, str],
    child_profile: dict,
) -> None:
    child_id = child_profile["child_profile"]["id"]

    session_resp = client.post(
        "/v1/chat/sessions",
        json={"child_id": child_id, "language": "en", "mode": "kid"},
        headers=guardian_auth,
    )
    assert session_resp.status_code == 200
    session_id = session_resp.json()["session"]["id"]

    revoke = client.post(
        "/v1/auth/revoke-consent",
        json={"child_id": child_id, "reason": "guardian_requested"},
        headers=guardian_auth,
    )
    assert revoke.status_code == 200

    msg = client.post(
        "/v1/chat/messages",
        json={"session_id": session_id, "text": "I feel sad", "voice_transcript_id": None},
        headers=guardian_auth,
    )
    assert msg.status_code == 403
    assert msg.json()["code"] == "consent_required"


def test_guardian_can_issue_child_session_token(
    client: TestClient,
    guardian_auth: dict[str, str],
    child_profile: dict,
) -> None:
    child_id = child_profile["child_profile"]["id"]

    token_response = client.post(
        "/v1/auth/issue-child-session",
        json={"child_id": child_id},
        headers=guardian_auth,
    )
    assert token_response.status_code == 200
    child_token = token_response.json()["session_token"]

    child_headers = {"Authorization": f"Bearer {child_token}"}
    session_response = client.post(
        "/v1/chat/sessions",
        json={"child_id": child_id, "language": "en", "mode": "kid"},
        headers=child_headers,
    )
    assert session_response.status_code == 200
