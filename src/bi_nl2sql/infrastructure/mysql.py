from __future__ import annotations

from typing import Any, Protocol


class MetadataRepository(Protocol):
    async def get_tenant(self, tenant_id: str) -> dict[str, Any]: ...
    async def list_tables(self, tenant_id: str) -> list[dict[str, Any]]: ...
    async def save_task(self, task: dict[str, Any]) -> None: ...
    async def append_event(self, event: dict[str, Any]) -> None: ...


class MySQLMetadataRepository:
    """Tenant-aware MySQL repository. Use asyncmy/aiomysql in production."""

    def __init__(self, dsn: str, pool_size: int = 20) -> None:
        self.dsn = dsn
        self.pool_size = pool_size

    async def get_tenant(self, tenant_id: str) -> dict[str, Any]:
        raise NotImplementedError("wire MySQL query here")

    async def list_tables(self, tenant_id: str) -> list[dict[str, Any]]:
        raise NotImplementedError("wire MySQL query here")

    async def save_task(self, task: dict[str, Any]) -> None:
        raise NotImplementedError("wire MySQL upsert here")

    async def append_event(self, event: dict[str, Any]) -> None:
        raise NotImplementedError("wire MySQL insert here")