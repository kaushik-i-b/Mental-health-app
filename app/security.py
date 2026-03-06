from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Iterable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings
from app.models import Role, SessionPrincipal
from app.store import store


_auth_scheme = HTTPBearer(auto_error=False)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    salt = settings.secret_key.encode("utf-8")
    return hmac.new(salt, password.encode("utf-8"), hashlib.sha256).hexdigest()


def mint_session_token(principal: SessionPrincipal, ttl_hours: int = 24) -> str:
    payload = f"{principal.subject_id}:{principal.role}:{int(utcnow().timestamp())}:{secrets.token_hex(16)}"
    signature = hmac.new(settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    token = f"{payload}.{signature}"
    store.set_session_token(token, principal)
    return token


def verify_session_token(token: str) -> SessionPrincipal | None:
    if "." not in token:
        return None
    payload, signature = token.rsplit(".", 1)
    expected = hmac.new(settings.secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return None

    parts = payload.split(":")
    if len(parts) < 4:
        return None

    issued_unix = int(parts[2])
    issued_at = datetime.fromtimestamp(issued_unix, tz=timezone.utc)
    if issued_at + timedelta(hours=24) < utcnow():
        return None

    return store.resolve_session_token(token)


def get_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_auth_scheme),
) -> SessionPrincipal:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    principal = verify_session_token(credentials.credentials)
    if principal is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return principal


def require_roles(*roles: Role):
    allowed = set(roles)

    def _dependency(principal: SessionPrincipal = Depends(get_principal)) -> SessionPrincipal:
        if principal.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {principal.role} is not allowed for this endpoint",
            )
        return principal

    return _dependency


def role_match(principal: SessionPrincipal, roles: Iterable[Role]) -> bool:
    return principal.role in set(roles)
