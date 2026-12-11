from __future__ import annotations

from bi_nl2sql.evaluation.dataset import EvalDataset
from bi_nl2sql.evaluation.gate import RegressionGate


def test_eval_dataset_loads() -> None:
    dataset = EvalDataset.load("eval/datasets/nl2sql_200.jsonl", dataset_id="nl2sql_200", version="v3")
    assert len(dataset.cases) == 5
    assert dataset.cases[0].gold_tables


def test_gate_passes() -> None:
    decision = RegressionGate().evaluate(schema_recall=0.87, sql_accuracy=0.81, p95_latency_ms=6120)
    assert decision.passed is True


def test_gate_blocks() -> None:
    decision = RegressionGate().evaluate(schema_recall=0.70, sql_accuracy=0.60, p95_latency_ms=15000)
    assert decision.passed is False
    assert len(decision.reasons) == 3