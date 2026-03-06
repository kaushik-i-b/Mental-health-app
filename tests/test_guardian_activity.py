from __future__ import annotations

from fastapi.testclient import TestClient


def test_guardian_activity_includes_flagged_events(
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

    create_escalation = client.post(
        "/v1/escalations",
        json={"child_id": child_id, "level": "L2", "reason": "manual review", "session_id": session_id},
        headers=guardian_auth,
    )
    assert create_escalation.status_code == 200

    digest = client.get("/v1/guardian/activity", headers=guardian_auth)
    assert digest.status_code == 200
    body = digest.json()
    assert body["flagged_events"] >= 1
    assert body["total_sessions"] >= 1
