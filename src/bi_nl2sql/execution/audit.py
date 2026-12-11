from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Protocol


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AuditRecord:
    tenant_id: str
    user_id: str
    action: str
    resource: str
    sql_text: str = ""
    scan_rows: int = 0
    result_rows: int = 0
    elapsed_ms: int = 0
    success: bool = True
    error_code: str = ""
    trace_id: str = ""
    occurred_at: str = field(default_factory=now)


class AuditSink(Protocol):
    async def write(self, record: AuditRecord) -> None: ...


class InMemoryAuditSink:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []

    async def write(self, record: AuditRecord) -> None:
        self.records.append(record)
        self.records = self.records[-10000:]


class AuditLogger:
    def __init__(self, sink: AuditSink) -> None:
        self.sink = sink

    async def log(self, record: AuditRecord) -> None:
        await self.sink.write(record)