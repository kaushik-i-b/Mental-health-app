from __future__ import annotations

from fastapi import HTTPException, status

from app.models import SessionPrincipal
from app.store import store


def ensure_guardian_owns_child(principal: SessionPrincipal, child_id: str) -> None:
    child = store.get_child(child_id)
    if child is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Child not found")
    if principal.role == "guardian" and child.guardian_id != principal.subject_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Child profile belongs to another guardian")
