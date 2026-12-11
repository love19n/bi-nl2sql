from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .api.routes_admin import router as admin_router
from .api.routes_eval import router as eval_router
from .attribution import AttributionEngine
from .catalog import SchemaCatalog
from .models import QueryRequest
from .retrieval import SchemaRetriever
from .sql_pipeline import MockLLM, SQLPipeline, Sandbox
from .workflow import EventBus, ExperienceStore, MemoryStore, QueryWorkflow, TaskRecord, TaskStore


@asynccontextmanager
async def lifespan(app: FastAPI):
    catalog = SchemaCatalog()
    sandbox = Sandbox(catalog)
    retriever = SchemaRetriever(catalog)
    llm = MockLLM(catalog)
    pipeline = SQLPipeline(catalog, retriever, llm, sandbox)
    attribution = AttributionEngine(catalog, sandbox)
    store = TaskStore()
    bus = EventBus()
    memory = MemoryStore()
    experience = ExperienceStore()
    workflow = QueryWorkflow(
        catalog=catalog,
        retriever=retriever,
        pipeline=pipeline,
        attribution=attribution,
        store=store,
        bus=bus,
        memory=memory,
        experience=experience,
    )
    app.state.workflow = workflow
    app.state.store = store
    app.state.catalog = catalog
    app.state.bus = bus
    yield


app = FastAPI(title="bi-nl2sql", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(admin_router)
app.include_router(eval_router)


def _task_to_dict(task: TaskRecord) -> dict[str, Any]:
    return {
        "task_id": task.task_id,
        "question": task.question,
        "session_id": task.session_id,
        "status": task.status,
        "stage": task.stage.value,
        "events": [event.model_dump(mode="json") for event in task.events],
        "result": task.result,
        "error": task.error,
        "created_at": task.created_at,
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/schema")
async def schema(request: Request) -> dict[str, Any]:
    catalog: SchemaCatalog = request.app.state.catalog
    return {
        "tables": [table.model_dump() for table in catalog.tables.values()],
        "metrics": [metric.model_dump() for metric in catalog.metrics.values()],
        "joins": [edge.model_dump() for edge in catalog.joins],
    }


@app.post("/api/v1/query")
async def query(request: Request, payload: QueryRequest) -> dict[str, Any]:
    workflow: QueryWorkflow = request.app.state.workflow
    store: TaskStore = request.app.state.store
    task = store.create(payload)
    await workflow.run(task.task_id, payload)
    updated = store.get(task.task_id)
    if not updated or not updated.result:
        raise HTTPException(status_code=500, detail=updated.error if updated else "task not found")
    return updated.result


@app.post("/api/v1/tasks")
async def create_task(request: Request, payload: QueryRequest) -> dict[str, Any]:
    workflow: QueryWorkflow = request.app.state.workflow
    store: TaskStore = request.app.state.store
    task = store.create(payload)
    asyncio.create_task(workflow.run(task.task_id, payload))
    return {"task_id": task.task_id, "status": "queued", "ws_url": f"/ws/tasks/{task.task_id}"}


@app.get("/api/v1/tasks/{task_id}")
async def get_task(request: Request, task_id: str) -> dict[str, Any]:
    store: TaskStore = request.app.state.store
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    return _task_to_dict(task)


@app.get("/api/v1/tasks/{task_id}/events")
async def get_events(request: Request, task_id: str) -> dict[str, Any]:
    store: TaskStore = request.app.state.store
    task = store.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    return {"task_id": task_id, "events": [event.model_dump(mode="json") for event in task.events]}


@app.post("/api/v1/tasks/{task_id}/cancel")
async def cancel_task(request: Request, task_id: str) -> dict[str, Any]:
    store: TaskStore = request.app.state.store
    if not store.cancel(task_id):
        raise HTTPException(status_code=404, detail="task not found")
    return {"task_id": task_id, "cancel_requested": True}


@app.websocket("/ws/tasks/{task_id}")
async def task_ws(websocket: WebSocket, task_id: str) -> None:
    store: TaskStore = websocket.app.state.store
    bus: EventBus = websocket.app.state.bus
    task = store.get(task_id)
    if not task:
        await websocket.close(code=4004)
        return

    await websocket.accept()
    queue = bus.subscribe(task_id)
    try:
        # Replay captured events so reconnect can resume.
        for event in task.events:
            await websocket.send_json(event.model_dump(mode="json"))

        while True:
            if task.status in {"completed", "failed", "cancelled"}:
                break
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15)
                await websocket.send_json(event.model_dump(mode="json"))
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "heartbeat", "task_id": task_id})
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(task_id, queue)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("bi_nl2sql.main:app", host="0.0.0.0", port=8000, reload=True)
