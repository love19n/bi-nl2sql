from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TenantQuota:
    tenant_id: str
    max_concurrent_queries: int = 8
    daily_queries: int = 5000
    max_scan_rows: int = 500_000_000
    max_result_rows: int = 10000
    max_tokens_per_day: int = 20_000_000


@dataclass
class ResourceLimits:
    max_execution_seconds: int = 30
    max_memory_mb: int = 4096
    max_result_rows: int = 10000


class QuotaManager:
    def __init__(self) -> None:
        self.quotas: dict[str, TenantQuota] = {}

    def register(self, quota: TenantQuota) -> None:
        self.quotas[quota.tenant_id] = quota

    def check(self, tenant_id: str, concurrent: int, scan_rows: int, result_rows: int) -> None:
        quota = self.quotas.get(tenant_id)
        if not quota:
            raise PermissionError(f"租户未配置配额: {tenant_id}")
        if concurrent > quota.max_concurrent_queries:
            raise RuntimeError("租户并发超限")
        if scan_rows > quota.max_scan_rows:
            raise RuntimeError("扫描行数超限")
        if result_rows > quota.max_result_rows:
            raise RuntimeError("结果行数超限")