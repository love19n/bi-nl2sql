from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

import asyncio

from .attribution import AttributionEngine
from .catalog import SchemaCatalog
from .models import QueryRequest, Stage, TaskEvent
from .retrieval import SchemaRetriever, cosine, embed
from .sql_pipeline import IntentParser, SQLPipeline


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class TaskRecord:
    task_id: str
    question: str
    session_id: str
    user_id: str = "demo"
    status: str = "queued"
    stage: Stage = Stage.CREATED
    events: list[TaskEvent] = field(default_factory=list)
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    cancel_requested: bool = False
    created_at: str = field(default_factory=_now)


class TaskStore:
    def __init__(self) -> None:
        self.tasks: dict[str, TaskRecord] = {}
        self.lock = threading.Lock()

    def create(self, request: QueryRequest) -> TaskRecord:
        task = TaskRecord(
            task_id=uuid.uuid4().hex,
            question=request.question,
            session_id=request.session_id or uuid.uuid4().hex,
            user_id=request.user_id,
        )
        with self.lock:
            self.tasks[task.task_id] = task
        return task

    def get(self, task_id: str) -> Optional[TaskRecord]:
        return self.tasks.get(task_id)

    def update(self, task_id: str, **kwargs: Any) -> None:
        with self.lock:
            task = self.tasks.get(task_id)
            if not task:
                return
            for key, value in kwargs.items():
                setattr(task, key, value)

    def append_event(
        self,
        task_id: str,
        stage: Stage,
        status: str = "running",
        message: str = "",
        payload: Optional[dict[str, Any]] = None,
    ) -> TaskEvent:
        with self.lock:
            task = self.tasks[task_id]
            event = TaskEvent(
                event_id=len(task.events) + 1,
                task_id=task_id,
                stage=stage,
                status=status,
                message=message,
                payload=payload or {},
                timestamp=_now(),
            )
            task.events.append(event)
            task.stage = stage
            task.status = status
            return event

    def cancel(self, task_id: str) -> bool:
        with self.lock:
            task = self.tasks.get(task_id)
            if not task:
                return False
            task.cancel_requested = True
            return True


class EventBus:
    def __init__(self) -> None:
        self.queues: dict[str, set[asyncio.Queue]] = {}

    def subscribe(self, task_id: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=200)
        self.queues.setdefault(task_id, set()).add(queue)
        return queue

    def unsubscribe(self, task_id: str, queue: asyncio.Queue) -> None:
        self.queues.get(task_id, set()).discard(queue)

    def publish(self, event: TaskEvent) -> None:
        for queue in list(self.queues.get(event.task_id, set())):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                pass


class MemoryStore:
    def __init__(self) -> None:
        self.sessions: dict[str, list[dict[str, str]]] = {}

    def get(self, session_id: str) -> list[dict[str, str]]:
        return list(self.sessions.get(session_id, []))

    def append(self, session_id: str, role: str, content: str) -> None:
        self.sessions.setdefault(session_id, []).append({"role": role, "content": content})
        self.sessions[session_id] = self.sessions[session_id][-10:]


class ExperienceStore:
    def __init__(self) -> None:
        self.entries: list[dict[str, Any]] = []

    def find(self, query: str, threshold: float = 0.5) -> Optional[dict[str, Any]]:
        query_vector = embed(query)
        best: Optional[dict[str, Any]] = None
        best_score = 0.0
        for entry in self.entries:
            score = cosine(query_vector, entry["vector"])
            if score > best_score:
                best, best_score = entry, score
        return best if best and best_score >= threshold else None

    def add(self, query: str, sql: str) -> None:
        self.entries.append({"query": query, "sql": sql, "vector": embed(query)})
        self.entries = self.entries[-200:]


class QueryWorkflow:
    def __init__(
        self,
        catalog: SchemaCatalog,
        retriever: SchemaRetriever,
        pipeline: SQLPipeline,
        attribution: AttributionEngine,
        store: TaskStore,
        bus: EventBus,
        memory: MemoryStore,
        experience: ExperienceStore,
    ) -> None:
        self.catalog = catalog
        self.retriever = retriever
        self.pipeline = pipeline
        self.attribution = attribution
        self.store = store
        self.bus = bus
        self.memory = memory
        self.experience = experience
        self.intent_parser = IntentParser(catalog)

    async def _emit(
        self,
        task_id: str,
        stage: Stage,
        message: str = "",
        payload: Optional[dict[str, Any]] = None,
        status: str = "running",
    ) -> None:
        event = self.store.append_event(task_id, stage, status=status, message=message, payload=payload or {})
        self.bus.publish(event)

    async def run(self, task_id: str, request: QueryRequest) -> None:
        task = self.store.get(task_id)
        if not task:
            return
        self.store.update(task_id, status="running", stage=Stage.PARSING)
        try:
            await self._emit(task_id, Stage.PARSING, "解析意图与业务域")
            intent = self.intent_parser.parse(request.question)
            await self._emit(task_id, Stage.ROUTING, "意图解析完成", intent.model_dump())

            if task.cancel_requested:
                await self._emit(task_id, Stage.CANCELLED, "任务已取消", status="cancelled")
                self.store.update(task_id, status="cancelled")
                return

            await self._emit(task_id, Stage.RETRIEVING, "Schema 混合检索")
            retrieval = self.retriever.retrieve(request.question, intent)

            experience = self.experience.find(request.question)
            if experience:
                await self._emit(
                    task_id,
                    Stage.RETRIEVING,
                    "命中经验库，复用相似 Query",
                    {"similar_query": experience["query"], "sql": experience["sql"]},
                )

            result = await self.pipeline.run(
                request.question,
                intent,
                retrieval,
                emit=lambda stage, message, payload: self._emit(task_id, stage, message, payload),
            )

            if result.get("error"):
                raise RuntimeError(result["error"])

            attribution = None
            if intent.intent == "attribution":
                await self._emit(task_id, Stage.ATTRIBUTING, "执行归因 Skill")
                attribution = self.attribution.run(request.question, intent)

            explanation = (
                f"根据问题「{request.question}」，使用 {intent.metrics[0] if intent.metrics else '销售额'} 指标，"
                f"按 {', '.join(intent.dimensions) or '无维度'} 聚合，返回 {len(result['rows'])} 行结果。"
            )
            response = {
                "task_id": task_id,
                "question": request.question,
                "intent": intent.model_dump(),
                "sql": result["sql"],
                "columns": result["columns"],
                "rows": result["rows"],
                "explanation": explanation,
                "attribution": attribution,
                "attempts": result["attempts"],
                "error": None,
            }

            self.memory.append(task.session_id, "user", request.question)
            self.memory.append(task.session_id, "assistant", explanation)
            if not result.get("error"):
                self.experience.add(request.question, result["sql"])

            self.store.update(task_id, status="completed", stage=Stage.COMPLETED, result=response)
            await self._emit(task_id, Stage.COMPLETED, "任务完成", {"result": response}, status="completed")
        except Exception as exc:  # noqa: BLE001
            self.store.update(task_id, status="failed", stage=Stage.FAILED, error=str(exc))
            await self._emit(task_id, Stage.FAILED, str(exc), status="failed")
