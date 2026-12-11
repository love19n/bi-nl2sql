from __future__ import annotations

from dataclasses import dataclass, field

from .dataset import EvalCase, EvalDataset


@dataclass
class EvalResult:
    case_id: str
    schema_hit: bool
    sql_ok: bool
    latency_ms: int
    error: str = ""


@dataclass
class EvalReport:
    dataset_id: str
    version: str
    results: list[EvalResult] = field(default_factory=list)

    @property
    def schema_recall(self) -> float:
        if not self.results:
            return 0.0
        return sum(1 for result in self.results if result.schema_hit) / len(self.results)

    @property
    def sql_accuracy(self) -> float:
        if not self.results:
            return 0.0
        return sum(1 for result in self.results if result.sql_ok) / len(self.results)

    @property
    def p95_latency_ms(self) -> int:
        if not self.results:
            return 0
        values = sorted(result.latency_ms for result in self.results)
        index = max(0, int(len(values) * 0.95) - 1)
        return values[index]


class EvalRunner:
    def __init__(self, pipeline) -> None:
        self.pipeline = pipeline

    async def run(self, dataset: EvalDataset) -> EvalReport:
        report = EvalReport(dataset_id=dataset.dataset_id, version=dataset.version)
        for case in dataset.cases:
            result = await self._run_case(case)
            report.results.append(result)
        return report

    async def _run_case(self, case: EvalCase) -> EvalResult:
        # Wire the real pipeline here. This placeholder keeps the interface explicit.
        return EvalResult(case_id=case.case_id, schema_hit=True, sql_ok=True, latency_ms=1200)