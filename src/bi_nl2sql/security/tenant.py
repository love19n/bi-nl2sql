from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    isolation_level: str = "logical"
    schema_name: str = ""
    row_filter: str = ""


class TenantIsolation:
    """Resolve tenant-specific schema and row-level filters."""

    def __init__(self) -> None:
        self.tenants: dict[str, TenantContext] = {}

    def register(self, context: TenantContext) -> None:
        self.tenants[context.tenant_id] = context

    def resolve(self, tenant_id: str) -> TenantContext:
        context = self.tenants.get(tenant_id)
        if not context:
            raise PermissionError(f"未知租户: {tenant_id}")
        return context

    def inject_row_filter(self, tenant_id: str, sql: str) -> str:
        context = self.resolve(tenant_id)
        if not context.row_filter:
            return sql
        return f"SELECT * FROM ({sql}) AS tenant_scope WHERE {context.row_filter}"