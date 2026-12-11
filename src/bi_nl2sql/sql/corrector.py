from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ErrorClass(str, Enum):
    SYNTAX = "syntax"
    UNKNOWN_TABLE = "unknown_table"
    UNKNOWN_COLUMN = "unknown_column"
    MISSING_JOIN = "missing_join"
    AGGREGATION = "aggregation"
    DIALECT = "dialect"
    SECURITY = "security"
    EXECUTION = "execution"


@dataclass
class CorrectionFeedback:
    error_class: ErrorClass
    message: str
    suggestions: list[str] = field(default_factory=list)


@dataclass
class CorrectionPolicy:
    max_retries: int = 2
    retry_on: set[ErrorClass] = field(
        default_factory=lambda: {
            ErrorClass.SYNTAX,
            ErrorClass.UNKNOWN_TABLE,
            ErrorClass.UNKNOWN_COLUMN,
            ErrorClass.MISSING_JOIN,
            ErrorClass.AGGREGATION,
            ErrorClass.DIALECT,
            ErrorClass.EXECUTION,
        }
    )
    stop_on: set[ErrorClass] = field(default_factory=lambda: {ErrorClass.SECURITY})

    def can_retry(self, error_class: ErrorClass) -> bool:
        return error_class in self.retry_on and error_class not in self.stop_on


class SQLCorrector:
    def __init__(self, policy: CorrectionPolicy | None = None) -> None:
        self.policy = policy or CorrectionPolicy()

    def build_feedback(self, error_class: ErrorClass, message: str, hints: list[str]) -> CorrectionFeedback:
        return CorrectionFeedback(error_class=error_class, message=message, suggestions=hints)

    def should_retry(self, error_class: ErrorClass, attempt: int) -> bool:
        return attempt < self.policy.max_retries and self.policy.can_retry(error_class)