from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from bi_nl2sql.evaluation.dataset import EvalDataset
from bi_nl2sql.evaluation.gate import RegressionGate
from bi_nl2sql.evaluation.runner import EvalRunner


async def main() -> None:
    parser = argparse.ArgumentParser(description="Run NL2SQL evaluation")
    parser.add_argument("--dataset", default="eval/datasets/nl2sql_200.jsonl")
    parser.add_argument("--output", default="eval/reports/latest.json")
    args = parser.parse_args()

    dataset = EvalDataset.load(args.dataset, dataset_id="nl2sql_200", version="v3")
    runner = EvalRunner(pipeline=None)
    report = await runner.run(dataset)
    decision = RegressionGate().evaluate(report.schema_recall, report.sql_accuracy, report.p95_latency_ms)
    payload = {
        "dataset": dataset.dataset_id,
        "version": dataset.version,
        "cases": len(dataset.cases),
        "schema_recall": report.schema_recall,
        "sql_accuracy": report.sql_accuracy,
        "p95_latency_ms": report.p95_latency_ms,
        "gate": {"passed": decision.passed, "reasons": decision.reasons},
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())