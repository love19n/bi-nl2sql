from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Protocol


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class DomainEvent:
    event_id: int
    aggregate_id: str
    event_type: str
    payload: dict[str, Any] = field(default_factory=dict)
    occurred_at: str = field(default_factory=now)


class EventBus(Protocol):
    async def publish(self, event: DomainEvent) -> None: ...


class InMemoryEventBus:
    def __init__(self) -> None:
        self.subscribers: dict[str, list[Callable[[DomainEvent], Awaitable[None]]]] = {}

    def subscribe(self, event_type: str, handler: Callable[[DomainEvent], Awaitable[None]]) -> None:
        self.subscribers.setdefault(event_type, []).append(handler)

    async def publish(self, event: DomainEvent) -> None:
        for handler in self.subscribers.get(event.event_type, []):
            await handler(event)