"""In-process real-time event hub (WebSocket fan-out).

Gate code is synchronous and may run in worker threads; ``publish`` is thread-safe
and hands events to asyncio subscriber queues on the main loop. On Cloud Run with
multiple instances this should be backed by Pub/Sub or Firestore listeners; the
interface stays the same.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

log = logging.getLogger("linesaathi.events")


@dataclass(eq=False)
class Subscription:
    org_id: str
    user_id: str | None
    queue: asyncio.Queue = field(default_factory=lambda: asyncio.Queue(maxsize=500))
    work_order_id: str | None = None


class EventHub:
    def __init__(self) -> None:
        self._subs: set[Subscription] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self, org_id: str, user_id: str | None = None, work_order_id: str | None = None) -> Subscription:
        if self._loop is None:
            self._loop = asyncio.get_running_loop()
        sub = Subscription(org_id=org_id, user_id=user_id, work_order_id=work_order_id)
        self._subs.add(sub)
        return sub

    def unsubscribe(self, sub: Subscription) -> None:
        self._subs.discard(sub)

    def publish(self, org_id: str, event: dict) -> None:
        targets = [s for s in self._subs if s.org_id == org_id and (
            not event.get("user_ids") or s.user_id is None or s.user_id in event["user_ids"])]
        if not targets or self._loop is None:
            return

        def deliver():
            for s in targets:
                try:
                    s.queue.put_nowait(event)
                except asyncio.QueueFull:
                    log.warning("Dropping event for slow subscriber %s", s.user_id)

        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if running is self._loop:
            deliver()
        elif not self._loop.is_closed():
            self._loop.call_soon_threadsafe(deliver)


hub = EventHub()
