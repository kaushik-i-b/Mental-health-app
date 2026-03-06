# On-Prem AI Mental Assistant API

FastAPI backend implementing a clinical, kid-mode (ages 8-12) mental assistant with:
- Guardian registration and consent controls
- Child profile management
- Chat sessions + SSE streaming responses
- Multilingual safety pipeline (English, Spanish, Hindi transliteration)
- Push-to-talk voice transcription and speech synthesis interfaces
- Crisis escalation workflows (guardian + hotline path)
- Guardian activity digest endpoint
- 30-day retention purge worker and immutable audit-chain logging

## Implemented API Surface

- `POST /v1/auth/register-guardian`
- `POST /v1/auth/create-child-profile`
- `POST /v1/auth/revoke-consent`
- `POST /v1/auth/issue-child-session`
- `POST /v1/chat/sessions`
- `POST /v1/chat/messages` (SSE)
- `POST /v1/voice/transcribe`
- `POST /v1/voice/synthesize`
- `GET /v1/voice/artifacts/{artifact_id}`
- `POST /v1/escalations`
- `GET /v1/guardian/activity`
- `GET /health`

## Local Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

## Running Tests

```bash
pytest
```

## Architecture Notes

- Runtime code is currently an in-memory reference implementation for rapid validation.
- `infra/k8s` includes k3s-oriented deployment manifests for API, inference, and data services.
- `infra/postgres/rls.sql` includes baseline row-level security policy examples for COPPA + HIPAA controls.

## Compliance/Safety Controls Included

- RBAC role checks: `child`, `guardian`, `clinician`, `ops_admin`
- Consent gate middleware blocks chat requests when consent is inactive
- Conservative safety policy with risk levels `L0`-`L3`
- Automatic escalation ticket generation at `L2/L3`
- Immutable audit records with hash chaining
- Retention worker purging expired records

## Production Hardening Gaps (next steps)

- Replace in-memory store with PostgreSQL + Redis + Qdrant adapters.
- Wire real llama.cpp / faster-whisper / Piper service calls.
- Add cryptographic key management (HSM/KMS) and full MFA verification flow.
- Add signed-object storage for audio artifacts.
- Expand clinical validation datasets and monitoring dashboards.
