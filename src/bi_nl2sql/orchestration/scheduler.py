from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class ScheduledTask:
    task_id: str
    tenant_id: str
    priority: int = 5
    timeout_seconds: int = 120


class TenantFairScheduler:
    """Round-robin across tenants with per-tenant concurrency limits."""

    def __init__(self, per_tenant_limit: int = 4, global_limit: int = 64) -> None:
        self.per_tenant_limit = per_tenant_limit
        self.global_limit = global_limit
        self.queues: dict[str, deque[ScheduledTask]] = {}
        self.running: dict[str, int] = {}
        self.active = 0
        self.lock = asyncio.Lock()

    async def submit(self, task: ScheduledTask) -> None:
        async with self.lock:
            self.queues.setdefault(task.tenant_id, deque()).append(task)

    async def acquire(self) -> ScheduledTask:
        while True:
            async with self.lock:
                for tenant_id, queue in list(self.queues.items()):
                    if not queue:
                        continue
                    if self.running.get(tenant_id, 0) >= self.per_tenant_limit:
                        continue
                    if self.active >= self.global_limit:
                        break
                    task = queue.popleft()
                    self.running[tenant_id] = self.running.get(tenant_id, 0) + 1
                    self.active += 1
                    return task
            await asyncio.sleep(0.01)

    async def release(self, task: ScheduledTask) -> None:
        async with self.lock:
            self.running[task.tenant_id] = max(0, self.running.get(task.tenant_id, 0) - 1)
            self.active = max(0, self.active - 1)