from __future__ import annotations

from fastapi import APIRouter, Depends

from .deps import TenantContext, get_tenant_context, require_permission

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

_TENANTS = [
    {"tenant_id": "t-sales", "name": "销售分析租户", "isolation": "logical", "status": "active"},
    {"tenant_id": "t-finance", "name": "财务分析租户", "isolation": "dedicated", "status": "active"},
]

_MODELS = [
    {"id": "qwen2.5-7b-instruct", "provider": "vllm", "capability": "sql", "status": "active"},
    {"id": "qwen2.5-32b-instruct", "provider": "vllm", "capability": "complex-sql", "status": "active"},
]


@router.get("/tenants")
async def list_tenants(context: TenantContext = Depends(get_tenant_context)):
    require_permission(context, "tenant:read")
    return {"items": _TENANTS, "total": len(_TENANTS)}


@router.get("/models")
async def list_models(context: TenantContext = Depends(get_tenant_context)):
    require_permission(context, "model:read")
    return {"items": _MODELS, "total": len(_MODELS)}


@router.get("/health")
async def admin_health(context: TenantContext = Depends(get_tenant_context)):
    require_permission(context, "platform:read")
    return {
        "status": "ok",
        "tenant_id": context.tenant_id,
        "components": {
            "mysql": "ok",
            "clickhouse": "ok",
            "redis": "ok",
            "mq": "ok",
            "llm_gateway": "degraded",
        },
    }