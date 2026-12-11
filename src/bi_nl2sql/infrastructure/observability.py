from __future__ import annotations

import json
import time
from contextlib import contextmanager
from dataclasses import dataclass, field


@dataclass
class Metrics:
    counters: dict[str, int] = field(default_factory=dict)
    histograms: dict[str, list[float]] = field(default_factory=dict)

    def incr(self, name: str, value: int = 1) -> None:
        self.counters[name] = self.counters.get(name, 0) + value

    def observe(self, name: str, value: float) -> None:
        self.histograms.setdefault(name, []).append(value)


METRICS = Metrics()


@contextmanager
def timed(name: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        METRICS.observe(name, (time.perf_counter() - start) * 1000)


def structured_log(event: str, **fields) -> str:
    return json.dumps({"event": event, **fields}, ensure_ascii=False)