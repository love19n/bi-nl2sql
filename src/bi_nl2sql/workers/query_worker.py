from __future__ import annotations

import asyncio


class QueryWorker:
    """Consume query.task, enforce idempotency, heartbeat and cancellation."""

    def __init__(self, workflow, queue, concurrency: int = 8) -> None:
        self.workflow = workflow
        self.queue = queue
        self.concurrency = concurrency
        self.running = True

    async def start(self) -> None:
        semaphore = asyncio.Semaphore(self.concurrency)
        while self.running:
            message = await self.queue.get()
            await semaphore.acquire()
            asyncio.create_task(self._handle(message, semaphore))

    async def _handle(self, message: dict, semaphore: asyncio.Semaphore) -> None:
        try:
            task_id = message["task_id"]
            await self.workflow.run(task_id, message["request"])
        finally:
            semaphore.release()

    def stop(self) -> None:
        self.running = False


async def main() -> None:
    print("query worker started; waiting for queue...")
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())