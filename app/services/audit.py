from __future__ import annotations

import hashlib
import json
from typing import Any

from app.models import AuditEntry, Role
from app.store import store


def _hash_payload(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def record_audit(
    *,
    actor_id: str,
    actor_role: Role,
    action: str,
    resource_type: str,
    resource_id: str,
    phi_touched: bool,
    metadata: dict[str, Any] | None = None,
) -> AuditEntry:
    prev_hash = store.audit_last_hash
    payload = {
        "prev_hash": prev_hash,
        "actor_id": actor_id,
        "actor_role": actor_role,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "phi_touched": phi_touched,
        "metadata": metadata or {},
    }
    entry_hash = _hash_payload(payload)
    entry = AuditEntry(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        phi_touched=phi_touched,
        metadata=metadata or {},
        prev_hash=prev_hash,
        entry_hash=entry_hash,
    )
    store.append_audit_entry(entry)
    return entry
