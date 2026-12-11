from __future__ import annotations

import sqlite3
import threading
import time
from datetime import date, timedelta
from typing import Any, Awaitable, Callable, Optional

from sqlglot import exp, parse_one
from sqlglot.errors import ParseError

from .catalog import SchemaCatalog
from .models import ErrorType, IntentResult, RetrievalResult, Stage, ValidationResult

EmitFn = Callable[[Stage, str, dict[str, Any]], Awaitable[None]]


def period_bounds(label: Optional[str]) -> tuple[str, str, str]:
    today = date.today()
    if label == "本月":
        start = today.replace(day=1)
        end = (start + timedelta(days=32)).replace(day=1)
        return start.isoformat(), end.isoformat(), "本月"
    if label == "今年":
        return date(today.year, 1, 1).isoformat(), date(today.year + 1, 1, 1).isoformat(), "今年"
    if label == "去年":
        return date(today.year - 1, 1, 1).isoformat(), date(today.year, 1, 1).isoformat(), "去年"
    if label == "上上个月":
        end = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
        start = (end - timedelta(days=1)).replace(day=1)
        return start.isoformat(), end.isoformat(), "上上个月"
    # default: 上个月
    end = today.replace(day=1)
    start = (end - timedelta(days=1)).replace(day=1)
    return start.isoformat(), end.isoformat(), "上个月"


def previous_bounds(start: str, end: str) -> tuple[str, str]:
    start_date = date.fromisoformat(start)
    previous_end = start_date
    previous_start = (start_date - timedelta(days=1)).replace(day=1)
    return previous_start.isoformat(), previous_end.isoformat()


class IntentParser:
    METRIC_HINTS = {
        "销售额": ["销售额", "营收", "gmv", "收入", "支付金额", "卖了多少"],
        "订单量": ["订单量", "订单数", "单量", "多少单"],
        "客单价": ["客单价", "平均订单金额"],
    }
    DIMENSION_HINTS = {
        "区域": ["区域", "地区", "省份", "华东", "华北", "华南"],
        "产品": ["产品", "商品", "品类"],
        "月份": ["月份", "月度", "每月", "趋势"],
        "渠道": ["渠道", "线上", "线下"],
    }
    DOMAIN_HINTS = {
        "sales": ["销售", "订单", "营收", "gmv", "金额"],
        "inventory": ["库存", "存货"],
        "finance": ["财务", "成本", "利润"],
    }

    def __init__(self, catalog: SchemaCatalog) -> None:
        self.catalog = catalog

    def parse(self, question: str) -> IntentResult:
        text = question.lower()
        intent = "attribution" if any(word in question for word in ["为什么", "原因", "归因", "下降", "上升", "变化"]) else "query"

        metrics = [
            name
            for name, hints in self.METRIC_HINTS.items()
            if any(hint.lower() in text for hint in hints)
        ]
        if not metrics:
            metrics = ["销售额"]

        dimensions = [
            name
            for name, hints in self.DIMENSION_HINTS.items()
            if any(hint.lower() in text for hint in hints)
        ]
        if intent == "attribution" and not dimensions:
            dimensions = ["区域"]

        filters: dict[str, Any] = {}
        if "线上" in question:
            filters["channel"] = "线上"
        elif "线下" in question:
            filters["channel"] = "线下"

        if "上个月" in question:
            time_range = "上个月"
        elif "本月" in question:
            time_range = "本月"
        elif "去年" in question:
            time_range = "去年"
        elif "今年" in question:
            time_range = "今年"
        else:
            time_range = "上个月"

        domain = next(
            (name for name, hints in self.DOMAIN_HINTS.items() if any(hint.lower() in text for hint in hints)),
            "sales",
        )

        candidate_tables = ["dwd_sales_order"]
        for dimension in dimensions:
            if dimension == "区域":
                candidate_tables.append("dim_region")
            elif dimension == "产品":
                candidate_tables.append("dim_product")

        return IntentResult(
            intent=intent,
            domain=domain,
            metrics=metrics,
            dimensions=dimensions,
            time_range=time_range,
            filters=filters,
            candidate_tables=list(dict.fromkeys(candidate_tables)),
            confidence=0.9 if metrics else 0.5,
        )


class MockLLM:
    """Template-based SQL generator. Replace generate() with a real LLM client."""

    METRIC_ALIASES = {"销售额": "sales_amount", "订单量": "order_count", "客单价": "avg_order_value"}

    def __init__(self, catalog: SchemaCatalog) -> None:
        self.catalog = catalog

    def _metric_expression(self, metric_name: str) -> str:
        metric = self.catalog.metrics.get(metric_name)
        return metric.expression if metric else "SUM(o.pay_amount)"

    def generate(
        self,
        question: str,
        intent: IntentResult,
        retrieval: Optional[RetrievalResult] = None,
        feedback: Optional[str] = None,
    ) -> str:
        metric_name = intent.metrics[0] if intent.metrics else "销售额"
        alias = self.METRIC_ALIASES.get(metric_name, "metric_value")
        metric_expression = self._metric_expression(metric_name)

        # On hard validation errors, fall back to a safe single-table query.
        fallback = bool(feedback and ("unknown column" in feedback or "unknown table" in feedback))

        select_parts = [f"{metric_expression} AS {alias}"]
        joins: list[str] = []
        group_by: list[str] = []

        if not fallback:
            if "区域" in intent.dimensions:
                select_parts.insert(0, "r.region_name AS region")
                joins.append("JOIN dim_region r ON o.region_id = r.region_id")
                group_by.append("r.region_name")
            if "产品" in intent.dimensions:
                select_parts.insert(0, "p.product_name AS product")
                joins.append("JOIN dim_product p ON o.product_id = p.product_id")
                group_by.append("p.product_name")
            if "月份" in intent.dimensions:
                select_parts.insert(0, "strftime('%Y-%m', o.order_date) AS month")
                group_by.append("strftime('%Y-%m', o.order_date)")
            if "渠道" in intent.dimensions:
                select_parts.insert(0, "o.channel AS channel")
                group_by.append("o.channel")

        where = ["o.status = 'paid'"]
        if intent.filters.get("channel") and not fallback:
            where.append(f"o.channel = '{intent.filters['channel']}'")

        start, end, _ = period_bounds(intent.time_range)
        where.append(f"o.order_date >= '{start}' AND o.order_date < '{end}'")

        sql = (
            f"SELECT {', '.join(select_parts)} "
            f"FROM dwd_sales_order o {' '.join(joins)} "
            f"WHERE {' AND '.join(where)}"
        )
        if group_by:
            sql += f" GROUP BY {', '.join(group_by)}"
        sql += f" ORDER BY {alias} DESC LIMIT 100"
        return sql


class SQLValidator:
    ALLOWED_FUNCS = {
        "SUM", "COUNT", "AVG", "MIN", "MAX", "ROUND", "COALESCE",
        "STRFTIME", "STR_TO_TIME", "TIME_TO_STR", "DATE_FORMAT",
        "DATE", "CAST", "ABS", "CONCAT", "SUBSTRING", "LENGTH", "LOWER", "UPPER",
    }
    FORBIDDEN_NODES = tuple(
        node
        for node in (
            getattr(exp, "Insert", None),
            getattr(exp, "Update", None),
            getattr(exp, "Delete", None),
            getattr(exp, "Create", None),
            getattr(exp, "Drop", None),
            getattr(exp, "Alter", None),
            getattr(exp, "AlterTable", None),
        )
        if node is not None
    )

    def __init__(self, catalog: SchemaCatalog) -> None:
        self.catalog = catalog

    def validate(self, sql: str) -> ValidationResult:
        try:
            tree = parse_one(sql, read="sqlite")
        except ParseError as exc:
            return ValidationResult(
                ok=False,
                error_type=ErrorType.SYNTAX,
                message=str(exc),
                suggestions=["检查语法、括号、关键字拼写"],
            )

        if not isinstance(tree, exp.Select):
            return ValidationResult(
                ok=False,
                error_type=ErrorType.SECURITY,
                message="只允许 SELECT 查询",
                suggestions=["移除 DDL/DML 语句"],
            )

        for node in tree.walk():
            if isinstance(node, self.FORBIDDEN_NODES):
                return ValidationResult(
                    ok=False,
                    error_type=ErrorType.SECURITY,
                    message="检测到非只读语句",
                    suggestions=["只生成 SELECT"],
                )

        tables = list(tree.find_all(exp.Table))
        table_names = [table.name.lower() for table in tables]
        if not table_names:
            return ValidationResult(ok=False, error_type=ErrorType.UNKNOWN_TABLE, message="没有识别到表")

        for table in tables:
            if table.name.lower() not in self.catalog.tables:
                return ValidationResult(
                    ok=False,
                    error_type=ErrorType.UNKNOWN_TABLE,
                    message=f"未知表: {table.name}",
                    suggestions=[f"可用表: {', '.join(self.catalog.tables)}"],
                )

        alias_map = {table.alias_or_name.lower(): table.name.lower() for table in tables}
        select_aliases = {
            alias.alias.lower()
            for alias in tree.find_all(exp.Alias)
            if alias.alias
        }

        for column in tree.find_all(exp.Column):
            column_name = column.name.lower()
            qualifier = column.table.lower()
            if qualifier:
                physical = alias_map.get(qualifier, qualifier)
                table = self.catalog.tables.get(physical)
                if table is None:
                    return ValidationResult(
                        ok=False,
                        error_type=ErrorType.UNKNOWN_TABLE,
                        message=f"未知表别名/表名: {qualifier}",
                    )
                if not any(col.name.lower() == column_name for col in table.columns):
                    return ValidationResult(
                        ok=False,
                        error_type=ErrorType.UNKNOWN_COLUMN,
                        message=f"表 {physical} 中不存在列 {column_name}",
                        suggestions=[f"该表可用列: {', '.join(col.name for col in table.columns)}"],
                    )
            else:
                if column_name in select_aliases:
                    continue
                found = False
                for table_name in set(table_names):
                    table = self.catalog.tables.get(table_name)
                    if table and any(col.name.lower() == column_name for col in table.columns):
                        found = True
                        break
                if not found:
                    return ValidationResult(
                        ok=False,
                        error_type=ErrorType.UNKNOWN_COLUMN,
                        message=f"未知列: {column_name}",
                    )

        joins = list(tree.find_all(exp.Join))
        for join in joins:
            if not join.args.get("on") and not join.args.get("using"):
                return ValidationResult(
                    ok=False,
                    error_type=ErrorType.MISSING_JOIN,
                    message="JOIN 缺少连接条件",
                    suggestions=[
                        f"{edge.left_table}.{edge.left_column}={edge.right_table}.{edge.right_column}"
                        for edge in self.catalog.joins
                    ],
                )
        if len(set(table_names)) > 1 and not joins:
            return ValidationResult(
                ok=False,
                error_type=ErrorType.MISSING_JOIN,
                message="多表查询缺少 JOIN",
                suggestions=[edge.model_dump() for edge in self.catalog.joins],
            )

        if not tree.args.get("limit"):
            return ValidationResult(
                ok=False,
                error_type=ErrorType.SECURITY,
                message="查询缺少 LIMIT",
                suggestions=["添加 LIMIT 100"],
            )

        for func in tree.find_all(exp.Func):
            # In sqlglot, boolean connectors (AND/OR/XOR) inherit from Func but are operators.
            if isinstance(func, exp.Connector):
                continue
            if isinstance(func, exp.Anonymous):
                name = str(
                    getattr(func, "this", "")
                    or getattr(func, "name", "")
                    or "ANONYMOUS"
                ).upper()
            else:
                name = func.sql_name().upper()
            if name and name not in self.ALLOWED_FUNCS:
                return ValidationResult(
                    ok=False,
                    error_type=ErrorType.DIALECT,
                    message=f"函数不在白名单: {name}",
                    suggestions=[f"允许函数: {', '.join(sorted(self.ALLOWED_FUNCS))}"],
                )

        return ValidationResult(ok=True, message="校验通过")


class Sandbox:
    """Read-only SQLite sandbox. Replace with ClickHouse read-only client in production."""

    def __init__(self, catalog: SchemaCatalog) -> None:
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        catalog.seed_sqlite(self.conn)
        self.conn.execute("PRAGMA query_only = ON")

    def execute(self, sql: str, max_rows: int = 200, timeout_ms: int = 3000) -> dict[str, Any]:
        with self.lock:
            started = time.monotonic()

            def progress_handler() -> int:
                return 1 if (time.monotonic() - started) * 1000 > timeout_ms else 0

            self.conn.set_progress_handler(progress_handler, 1000)
            try:
                cursor = self.conn.execute(sql)
                rows = cursor.fetchmany(max_rows)
                columns = [description[0] for description in cursor.description] if cursor.description else []
                return {
                    "ok": True,
                    "columns": columns,
                    "rows": [dict(row) for row in rows],
                    "truncated": len(rows) == max_rows,
                }
            except Exception as exc:  # noqa: BLE001
                return {"ok": False, "error": str(exc)}
            finally:
                self.conn.set_progress_handler(None, 1000)


class SQLPipeline:
    def __init__(
        self,
        catalog: SchemaCatalog,
        retriever,
        llm: MockLLM,
        sandbox: Sandbox,
        max_retries: int = 2,
    ) -> None:
        self.catalog = catalog
        self.retriever = retriever
        self.llm = llm
        self.sandbox = sandbox
        self.validator = SQLValidator(catalog)
        self.max_retries = max_retries

    async def run(
        self,
        question: str,
        intent: IntentResult,
        retrieval: RetrievalResult,
        emit: Optional[EmitFn] = None,
    ) -> dict[str, Any]:
        feedback: Optional[str] = None
        sql = ""
        attempts = 0

        for attempt in range(self.max_retries + 1):
            attempts = attempt + 1
            if emit:
                await emit(Stage.GENERATING, f"生成 SQL（第 {attempts} 次）", {"attempt": attempts})
            sql = self.llm.generate(question, intent, retrieval, feedback)

            if emit:
                await emit(Stage.VALIDATING, "SQL 静态校验", {"sql": sql})
            validation = self.validator.validate(sql)
            if not validation.ok:
                feedback = f"{validation.error_type.value}: {validation.message}；建议: {validation.suggestions}"
                if validation.error_type == ErrorType.SECURITY:
                    break
                continue

            if emit:
                await emit(Stage.EXECUTING, "沙箱执行 SQL", {"sql": sql})
            result = self.sandbox.execute(sql)
            if result.get("ok"):
                return {
                    "sql": sql,
                    "columns": result.get("columns", []),
                    "rows": result.get("rows", []),
                    "attempts": attempts,
                    "error": None,
                }
            feedback = f"execution_error: {result.get('error')}"

        return {
            "sql": sql,
            "columns": [],
            "rows": [],
            "attempts": attempts,
            "error": feedback or "SQL 生成失败",
        }
