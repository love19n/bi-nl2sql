from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GateThresholds:
    min_schema_recall: float = 0.85
    min_sql_accuracy: float = 0.78
    max_p95_latency_ms: int = 10000


@dataclass
class GateDecision:
    passed: bool
    reasons: list[str]


class RegressionGate:
    def __init__(self, thresholds: GateThresholds | None = None) -> None:
        self.thresholds = thresholds or GateThresholds()

    def evaluate(self, schema_recall: float, sql_accuracy: float, p95_latency_ms: int) -> GateDecision:
        reasons: list[str] = []
        if schema_recall < self.thresholds.min_schema_recall:
            reasons.append(f"Schema Recall 低于阈值: {schema_recall:.2%}")
        if sql_accuracy < self.thresholds.min_sql_accuracy:
            reasons.append(f"SQL 准确率低于阈值: {sql_accuracy:.2%}")
        if p95_latency_ms > self.thresholds.max_p95_latency_ms:
            reasons.append(f"P95 延迟超限: {p95_latency_ms}ms")
        return GateDecision(passed=not reasons, reasons=reasons)