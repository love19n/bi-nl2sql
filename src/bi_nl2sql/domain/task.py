from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Task:
    task_id: str
    tenant_id: str
    user_id: str
    question: str
    status: str = "queued"
    stage: str = "created"
    attempts: int = 0
    created_at: str = field(default_factory=now)
    updated_at: str = field(default_factory=now)

    def touch(self, stage: str, status: str = "running") -> None:
        self.stage = stage
        self.status = status
        self.updated_at = now()