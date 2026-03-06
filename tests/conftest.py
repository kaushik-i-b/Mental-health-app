from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.store import store


@pytest.fixture(autouse=True)
def reset_store() -> None:
    store.reset()


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def guardian_auth(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/v1/auth/register-guardian",
        json={"email": "guardian@example.com", "phone": "+15550001234", "password": "secure-pass"},
    )
    assert response.status_code == 200
    token = response.json()["session_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def child_profile(client: TestClient, guardian_auth: dict[str, str]) -> dict:
    response = client.post(
        "/v1/auth/create-child-profile",
        json={
            "display_name": "Ari",
            "age": 10,
            "preferred_languages": ["en", "es", "hi"],
            "policy_version": "coppa-hipaa-v1",
        },
        headers=guardian_auth,
    )
    assert response.status_code == 200
    return response.json()
