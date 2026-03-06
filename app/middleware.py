from __future__ import annotations

import json

from fastapi import status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.types import ASGIApp

from app.store import store


class ConsentGateMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        if request.method == "POST" and request.url.path in {"/v1/chat/sessions", "/v1/chat/messages"}:
            body = await request.body()
            try:
                payload = json.loads(body.decode("utf-8") or "{}")
            except json.JSONDecodeError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Invalid JSON body"},
                )

            child_id = payload.get("child_id")
            if request.url.path == "/v1/chat/messages":
                session_id = payload.get("session_id")
                if not session_id:
                    return JSONResponse(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        content={"detail": "session_id is required"},
                    )
                session = store.get_chat_session(session_id)
                if session is None:
                    return JSONResponse(
                        status_code=status.HTTP_404_NOT_FOUND,
                        content={"detail": "Session not found"},
                    )
                child_id = session.child_id

            if not child_id:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "child_id is required"},
                )

            if store.get_active_consent(child_id) is None:
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={
                        "detail": "Active guardian consent is required for child chat sessions",
                        "code": "consent_required",
                    },
                )

        return await call_next(request)
