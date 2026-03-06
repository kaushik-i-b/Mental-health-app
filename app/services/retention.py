from __future__ import annotations

import asyncio
from contextlib import suppress
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.services.audit import record_audit
from app.store import store


def purge_expired_data(now: datetime | None = None) -> dict[str, int]:
    current = now or datetime.now(timezone.utc)
    transcript_cutoff = current - timedelta(days=settings.retention_days)
    removed = store.purge_expired(current, transcript_cutoff)

    record_audit(
        actor_id="system",
        actor_role="ops_admin",
        action="retention_purge",
        resource_type="retention",
        resource_id=f"purge_{int(current.timestamp())}",
        phi_touched=True,
        metadata={"removed": removed, "retention_days": settings.retention_days},
    )
    return removed


async def retention_loop(stop_event: asyncio.Event, interval_seconds: int = 3600) -> None:
    while not stop_event.is_set():
        purge_expired_data()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
        except TimeoutError:
            continue


async def stop_retention_task(task: asyncio.Task[None], stop_event: asyncio.Event) -> None:
    stop_event.set()
    with suppress(asyncio.CancelledError):
        await task
