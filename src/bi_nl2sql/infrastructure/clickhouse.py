from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class QuerySettings:
    max_execution_time: int = 30
    max_memory_usage: int = 4 * 1024 * 1024 * 1024
    max_result_rows: int = 10000
    max_bytes_to_read: int = 500 * 1024 * 1024 * 1024


class ClickHouseClient:
    """Read-only ClickHouse client with per-tenant settings."""

    def __init__(self, host: str, database: str, settings: QuerySettings | None = None) -> None:
        self.host = host
        self.database = database
        self.settings = settings or QuerySettings()

    async def execute_readonly(self, sql: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        # Use clickhouse-connect / aiochclient in production.
        raise NotImplementedError("wire ClickHouse read-only execution here")