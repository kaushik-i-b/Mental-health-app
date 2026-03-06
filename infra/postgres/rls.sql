-- COPPA + HIPAA aligned baseline schema and row-level security policies.
-- This file is intentionally provider-neutral and can be adapted to Alembic migrations.

CREATE TABLE IF NOT EXISTS guardians (
  id TEXT PRIMARY KEY,
  email TEXT NOT NULL,
  phone TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS children (
  id TEXT PRIMARY KEY,
  guardian_id TEXT NOT NULL REFERENCES guardians(id),
  display_name TEXT NOT NULL,
  age INTEGER NOT NULL CHECK (age BETWEEN 8 AND 12),
  mode TEXT NOT NULL DEFAULT 'kid',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS consent_records (
  id TEXT PRIMARY KEY,
  child_id TEXT NOT NULL REFERENCES children(id),
  guardian_id TEXT NOT NULL REFERENCES guardians(id),
  policy_version TEXT NOT NULL,
  signature_hash TEXT NOT NULL,
  granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  revoked_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS chat_sessions (
  id TEXT PRIMARY KEY,
  child_id TEXT NOT NULL REFERENCES children(id),
  language TEXT NOT NULL,
  risk_state TEXT NOT NULL,
  safety_level TEXT NOT NULL,
  retention_expiry TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS escalations (
  id TEXT PRIMARY KEY,
  child_id TEXT NOT NULL REFERENCES children(id),
  level TEXT NOT NULL,
  reason TEXT NOT NULL,
  session_id TEXT,
  status TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE guardians ENABLE ROW LEVEL SECURITY;
ALTER TABLE children ENABLE ROW LEVEL SECURITY;
ALTER TABLE consent_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE escalations ENABLE ROW LEVEL SECURITY;

-- Guardrails assume app sets session variables: app.role and app.guardian_id.
CREATE POLICY children_guardian_read ON children
  FOR SELECT
  USING (
    current_setting('app.role', true) IN ('clinician', 'ops_admin')
    OR guardian_id = current_setting('app.guardian_id', true)
  );

CREATE POLICY chat_sessions_guardian_read ON chat_sessions
  FOR SELECT
  USING (
    current_setting('app.role', true) IN ('clinician', 'ops_admin')
    OR child_id IN (
      SELECT id FROM children WHERE guardian_id = current_setting('app.guardian_id', true)
    )
  );

CREATE POLICY escalations_guardian_read ON escalations
  FOR SELECT
  USING (
    current_setting('app.role', true) IN ('clinician', 'ops_admin')
    OR child_id IN (
      SELECT id FROM children WHERE guardian_id = current_setting('app.guardian_id', true)
    )
  );
