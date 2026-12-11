from __future__ import annotations

import asyncio
from dataclasses import dataclass


@dataclass
class LockToken:
    key: str
    token: str


class RedisCache:
    def __init__(self, url: str) -> None:
        self.url = url

    async def get(self, key: str) -> str | None:
        raise NotImplementedError("wire redis get here")

    async def set(self, key: str, value: str, ttl_seconds: int = 300) -> None:
        raise NotImplementedError("wire redis set here")


class DistributedLock:
    """SET NX PX + Lua release. Replace with Redis client calls."""

    def __init__(self, url: str) -> None:
        self.url = url

    async def acquire(self, key: str, ttl_seconds: int = 30) -> LockToken:
        raise NotImplementedError("wire redis SET NX PX here")

    async def release(self, token: LockToken) -> None:
        raise NotImplementedError("wire redis Lua release here")


class EventStream:
    def __init__(self, url: str, stream: str) -> None:
        self.url = url
        self.stream = stream

    async def publish(self, event: dict) -> str:
        raise NotImplementedError("wire redis XADD here")

    async def read(self, last_id: str = "0-0", count: int = 100) -> list[dict]:
        raise NotImplementedError("wire redis XREAD here")