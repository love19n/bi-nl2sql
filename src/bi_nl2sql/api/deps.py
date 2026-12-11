from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import Header, HTTPException


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    user_id: str
    roles: tuple[str, ...]
    trace_id: str


async def get_tenant_context(
    x_tenant_id: Optional[str] = Header(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_roles: str = Header(default="analyst"),
    x_trace_id: Optional[str] = Header(default=None),
) -> TenantContext:
    if not x_tenant_id or not x_user_id:
        raise HTTPException(status_code=401, detail="缺少租户或用户身份")
    return TenantContext(
        tenant_id=x_tenant_id,
        user_id=x_user_id,
        roles=tuple(role.strip() for role in x_roles.split(",") if role.strip()),
        trace_id=x_trace_id or "trace-unknown",
    )


def require_permission(context: TenantContext, permission: str) -> None:
    if "admin" in context.roles:
        return
    if permission not in context.roles and "analyst" not in context.roles:
        raise HTTPException(status_code=403, detail=f"缺少权限: {permission}")