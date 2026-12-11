from __future__ import annotations

from fastapi import APIRouter, Depends

from .deps import TenantContext, get_tenant_context, require_permission

router = APIRouter(prefix="/api/v1/eval", tags=["evaluation"])

_DATASETS = [
    {"id": "nl2sql_200", "cases": 200, "version": "v3", "domains": ["sales", "inventory", "finance"]},
    {"id": "attribution_50", "cases": 50, "version": "v2", "domains": ["sales", "finance"]},
]

_RUNS = [
    {
        "run_id": "run-20261201-01",
        "dataset": "nl2sql_200",
        "schema_recall": 0.87,
        "sql_accuracy": 0.81,
        "gate": "passed",
        "created_at": "2026-12-01T10:00:00Z",
    }
]


@router.get("/datasets")
async def list_datasets(context: TenantContext = Depends(get_tenant_context)):
    require_permission(context, "eval:read")
    return {"items": _DATASETS, "total": len(_DATASETS)}


@router.get("/runs")
async def list_runs(context: TenantContext = Depends(get_tenant_context)):
    require_permission(context, "eval:read")
    return {"items": _RUNS, "total": len(_RUNS)}


@router.get("/gate")
async def gate_status(context: TenantContext = Depends(get_tenant_context)):
    require_permission(context, "eval:read")
    return {
        "enabled": True,
        "thresholds": {"schema_recall": 0.85, "sql_accuracy": 0.78, "p95_latency_ms": 10000},
        "latest": _RUNS[0],
    }