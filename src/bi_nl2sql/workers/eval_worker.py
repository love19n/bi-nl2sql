from __future__ import annotations


class EvalWorker:
    """Consume eval.task, run the evaluation suite, persist reports and gate result."""

    def __init__(self, runner, gate, queue, sink) -> None:
        self.runner = runner
        self.gate = gate
        self.queue = queue
        self.sink = sink

    async def start(self) -> None:
        while True:
            job = await self.queue.get()
            report = await self.runner.run(job["dataset"])
            decision = self.gate.evaluate(
                schema_recall=report.schema_recall,
                sql_accuracy=report.sql_accuracy,
                p95_latency_ms=report.p95_latency_ms,
            )
            await self.sink.write({"run_id": job["run_id"], "report": report, "gate": decision})


async def main() -> None:
    import asyncio
    print("eval worker started; waiting for queue...")
    await asyncio.Event().wait()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())