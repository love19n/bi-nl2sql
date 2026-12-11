from __future__ import annotations

from typing import Any

from .catalog import SchemaCatalog
from .models import IntentResult
from .sql_pipeline import Sandbox, period_bounds, previous_bounds


class AttributionEngine:
    """Deterministic attribution skill: the model only selects and narrates."""

    DIMENSION_SQL = {
        "区域": ("r.region_name", "JOIN dim_region r ON o.region_id = r.region_id", "r.region_name"),
        "产品": ("p.product_name", "JOIN dim_product p ON o.product_id = p.product_id", "p.product_name"),
        "月份": ("strftime('%Y-%m', o.order_date)", "", "strftime('%Y-%m', o.order_date)"),
        "渠道": ("o.channel", "", "o.channel"),
    }

    def __init__(self, catalog: SchemaCatalog, sandbox: Sandbox) -> None:
        self.catalog = catalog
        self.sandbox = sandbox

    def _metric_expression(self, metric_name: str) -> str:
        metric = self.catalog.metrics.get(metric_name)
        return metric.expression if metric else "SUM(o.pay_amount)"

    def _query(self, metric: str, dimension: str, start: str, end: str) -> dict[str, float]:
        select_expr, join_sql, group_expr = self.DIMENSION_SQL.get(
            dimension, self.DIMENSION_SQL["区域"]
        )
        metric_expr = self._metric_expression(metric)
        sql = (
            f"SELECT {select_expr} AS dim_value, {metric_expr} AS metric_value "
            f"FROM dwd_sales_order o {join_sql} "
            f"WHERE o.status = 'paid' AND o.order_date >= '{start}' AND o.order_date < '{end}' "
            f"GROUP BY {group_expr} ORDER BY metric_value DESC LIMIT 100"
        )
        result = self.sandbox.execute(sql)
        if not result.get("ok"):
            return {}
        return {
            str(row["dim_value"]): float(row["metric_value"] or 0)
            for row in result.get("rows", [])
        }

    def run(self, question: str, intent: IntentResult) -> dict[str, Any]:
        metric = intent.metrics[0] if intent.metrics else "销售额"
        dimension = intent.dimensions[0] if intent.dimensions else "区域"
        current_start, current_end, current_label = period_bounds(intent.time_range or "上个月")
        baseline_start, baseline_end = previous_bounds(current_start, current_end)

        current = self._query(metric, dimension, current_start, current_end)
        baseline = self._query(metric, dimension, baseline_start, baseline_end)

        all_dimensions = sorted(set(current) | set(baseline))
        total_current = sum(current.values())
        total_baseline = sum(baseline.values())
        total_delta = total_current - total_baseline

        rows: list[dict[str, Any]] = []
        for dim_value in all_dimensions:
            current_value = current.get(dim_value, 0.0)
            baseline_value = baseline.get(dim_value, 0.0)
            delta = current_value - baseline_value
            contribution = (delta / total_delta) if total_delta else 0.0
            rows.append(
                {
                    "dimension": dim_value,
                    "current": round(current_value, 2),
                    "baseline": round(baseline_value, 2),
                    "delta": round(delta, 2),
                    "contribution": round(contribution, 4),
                }
            )
        rows.sort(key=lambda item: abs(item["delta"]), reverse=True)

        direction = "下降" if total_delta < 0 else "上升"
        summary = (
            f"{current_label}的{metric}为 {total_current:,.2f}，对比上一周期 {total_baseline:,.2f}，"
            f"整体{direction} {abs(total_delta):,.2f}。"
        )
        if rows:
            summary += f" 变化最大的{dimension}是「{rows[0]['dimension']}」，贡献 {rows[0]['contribution']:.1%}。"

        return {
            "metric": metric,
            "dimension": dimension,
            "current_period": {"label": current_label, "start": current_start, "end": current_end},
            "baseline_period": {"start": baseline_start, "end": baseline_end},
            "total_current": round(total_current, 2),
            "total_baseline": round(total_baseline, 2),
            "total_delta": round(total_delta, 2),
            "rows": rows,
            "summary": summary,
        }
