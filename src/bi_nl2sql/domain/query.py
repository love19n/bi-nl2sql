from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class QueryIntent:
    intent: str
    domain: str
    metrics: list[str] = field(default_factory=list)
    dimensions: list[str] = field(default_factory=list)
    time_range: dict[str, str] = field(default_factory=dict)
    filters: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0


@dataclass
class SQLCandidate:
    sql: str
    explanation: str = ""
    assumptions: list[str] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[dict[str, Any]]
    scanned_rows: int = 0
    elapsed_ms: int = 0
    truncated: bool = False