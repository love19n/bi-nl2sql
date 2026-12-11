from __future__ import annotations

import asyncio


class AttributionWorker:
    """Independent worker pool so long attribution jobs do not block queries."""

    def __init__(self, attribution_engine, queue, concurrency: int = 4) -> None:
        self.attribution_engine = attribution_engine
        self.queue = queue
        self.concurrency = concurrency

    async def start(self) -> None:
        semaphore = asyncio.Semaphore(self.concurrency)
        while True:
            job = await self.queue.get()
            await semaphore.acquire()
            asyncio.create_task(self._run(job, semaphore))

    async def _run(self, job: dict, semaphore: asyncio.Semaphore) -> None:
        try:
            self.attribution_engine.run(job["question"], job["intent"])
        finally:
            semaphore.release()


async def main() -> None:
    print("attribution worker started; waiting for queue...")
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())