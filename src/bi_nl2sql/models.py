from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class Stage(str, Enum):
    CREATED = "created"
    PARSING = "parsing"
    ROUTING = "routing"
    RETRIEVING = "retrieving"
    GENERATING = "generating"
    VALIDATING = "validating"
    EXECUTING = "executing"
    FORMATTING = "formatting"
    ATTRIBUTING = "attributing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ErrorType(str, Enum):
    SYNTAX = "syntax_error"
    UNKNOWN_TABLE = "unknown_table"
    UNKNOWN_COLUMN = "unknown_column"
    AMBIGUOUS_COLUMN = "ambiguous_column"
    MISSING_JOIN = "missing_join"
    AGGREGATION = "aggregation_error"
    DIALECT = "dialect_error"
    SECURITY = "security_violation"
    EXECUTION = "execution_error"


class SchemaColumn(BaseModel):
    name: str
    type: str = "TEXT"
    description: str = ""
    synonyms: list[str] = Field(default_factory=list)
    sample_values: list[str] = Field(default_factory=list)
    primary_key: bool = False
    foreign_key: bool = False


class SchemaTable(BaseModel):
    name: str
    description: str
    columns: list[SchemaColumn]
    synonyms: list[str] = Field(default_factory=list)


class Metric(BaseModel):
    name: str
    expression: str
    description: str
    synonyms: list[str] = Field(default_factory=list)
    base_table: str = "dwd_sales_order"


class JoinEdge(BaseModel):
    left_table: str
    left_column: str
    right_table: str
    right_column: str


class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    user_id: str = "demo"


class IntentResult(BaseModel):
    intent: str = "query"
    domain: Optional[str] = None
    metrics: list[str] = Field(default_factory=list)
    dimensions: list[str] = Field(default_factory=list)
    time_range: Optional[str] = None
    filters: dict[str, Any] = Field(default_factory=dict)
    candidate_tables: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class RetrievalResult(BaseModel):
    tables: list[str]
    columns: dict[str, list[str]]
    join_edges: list[JoinEdge]
    scores: dict[str, float]
    debug: dict[str, Any] = Field(default_factory=dict)


class ValidationResult(BaseModel):
    ok: bool
    error_type: Optional[ErrorType] = None
    message: str = ""
    suggestions: list[Any] = Field(default_factory=list)


class TaskEvent(BaseModel):
    event_id: int
    task_id: str
    stage: Stage
    status: str = "running"
    message: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: str


class QueryResponse(BaseModel):
    task_id: str
    question: str
    intent: IntentResult
    sql: Optional[str] = None
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    explanation: str = ""
    attribution: Optional[dict[str, Any]] = None
    attempts: int = 0
    error: Optional[str] = None
