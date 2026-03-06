from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes_auth import router as auth_router
from app.api.routes_chat import router as chat_router
from app.api.routes_escalation import router as escalation_router
from app.api.routes_guardian import router as guardian_router
from app.api.routes_voice import router as voice_router
from app.config import settings
from app.middleware import ConsentGateMiddleware
from app.services.retention import retention_loop, stop_retention_task


@asynccontextmanager
async def lifespan(_: FastAPI):
    stop_event = asyncio.Event()
    retention_task = asyncio.create_task(retention_loop(stop_event=stop_event, interval_seconds=3600))
    try:
        yield
    finally:
        await stop_retention_task(retention_task, stop_event)


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(ConsentGateMiddleware)

app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(voice_router)
app.include_router(escalation_router)
app.include_router(guardian_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
