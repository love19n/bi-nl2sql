from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class EvalCase:
    case_id: str
    question: str
    gold_tables: list[str] = field(default_factory=list)
    gold_sql: str = ""
    difficulty: str = "medium"
    tags: list[str] = field(default_factory=list)


@dataclass
class EvalDataset:
    dataset_id: str
    version: str
    cases: list[EvalCase]

    @classmethod
    def load(cls, path: str | Path, dataset_id: str, version: str = "v1") -> "EvalDataset":
        cases: list[EvalCase] = []
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                row = json.loads(line)
                cases.append(
                    EvalCase(
                        case_id=row.get("case_id", f"case-{len(cases) + 1}"),
                        question=row["question"],
                        gold_tables=row.get("gold_tables", []),
                        gold_sql=row.get("gold_sql", ""),
                        difficulty=row.get("difficulty", "medium"),
                        tags=row.get("tags", []),
                    )
                )
        return cls(dataset_id=dataset_id, version=version, cases=cases)

    def split(self, ratio: float = 0.8) -> tuple[list[EvalCase], list[EvalCase]]:
        cut = int(len(self.cases) * ratio)
        return self.cases[:cut], self.cases[cut:]