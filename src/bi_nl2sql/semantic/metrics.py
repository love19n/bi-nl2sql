from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MetricDefinition:
    metric_id: str
    name: str
    expression: str
    base_table: str
    synonyms: list[str] = field(default_factory=list)
    dimensions: list[str] = field(default_factory=list)
    unit: str = ""
    version: int = 1
    status: str = "active"
    description: str = ""


@dataclass
class DimensionDefinition:
    dimension_id: str
    name: str
    hierarchy: list[str] = field(default_factory=list)
    synonyms: list[str] = field(default_factory=list)


class MetricRegistry:
    def __init__(self) -> None:
        self.metrics: dict[str, MetricDefinition] = {}
        self.dimensions: dict[str, DimensionDefinition] = {}

    def register_metric(self, metric: MetricDefinition) -> None:
        existing = self.metrics.get(metric.metric_id)
        if existing:
            metric.version = existing.version + 1
        self.metrics[metric.metric_id] = metric

    def register_dimension(self, dimension: DimensionDefinition) -> None:
        self.dimensions[dimension.dimension_id] = dimension

    def resolve(self, term: str) -> Optional[MetricDefinition]:
        normalized = term.strip().lower()
        for metric in self.metrics.values():
            if normalized == metric.name.lower() or normalized in {s.lower() for s in metric.synonyms}:
                return metric
        return None