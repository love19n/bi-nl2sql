from __future__ import annotations

import sqlite3
from datetime import date

from .models import JoinEdge, Metric, SchemaColumn, SchemaTable


def recent_months(count: int = 3) -> list[str]:
    """Return the last `count` months in ascending order, e.g. ['2026-10', '2026-11', '2026-12']."""
    year, month = date.today().year, date.today().month
    months: list[str] = []
    for _ in range(count):
        months.append(f"{year:04d}-{month:02d}")
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    return list(reversed(months))


class SchemaCatalog:
    """Demo 版 Schema 元数据 + 指标 + Join 图 + 演示数据。"""

    def __init__(self) -> None:
        self.tables = {t.name: t for t in self._build_tables()}
        self.metrics = {m.name: m for m in self._build_metrics()}
        self.joins = self._build_joins()

    def _build_tables(self) -> list[SchemaTable]:
        return [
            SchemaTable(
                name="dwd_sales_order",
                description="销售订单事实表，一行一个订单",
                synonyms=["订单", "销售", "sales", "order"],
                columns=[
                    SchemaColumn(name="order_id", type="TEXT", description="订单 ID", primary_key=True),
                    SchemaColumn(name="order_date", type="TEXT", description="下单日期", synonyms=["日期", "时间", "月份"]),
                    SchemaColumn(name="region_id", type="TEXT", description="区域 ID", foreign_key=True),
                    SchemaColumn(name="product_id", type="TEXT", description="产品 ID", foreign_key=True),
                    SchemaColumn(name="channel", type="TEXT", description="销售渠道", synonyms=["渠道"], sample_values=["线上", "线下"]),
                    SchemaColumn(name="order_amount", type="REAL", description="订单金额", synonyms=["下单金额"]),
                    SchemaColumn(name="pay_amount", type="REAL", description="支付金额", synonyms=["销售额", "营收", "GMV", "收入"]),
                    SchemaColumn(name="status", type="TEXT", description="订单状态", sample_values=["paid", "refunded"]),
                ],
            ),
            SchemaTable(
                name="dim_region",
                description="区域维度表",
                synonyms=["区域", "地区", "省份"],
                columns=[
                    SchemaColumn(name="region_id", type="TEXT", description="区域 ID", primary_key=True),
                    SchemaColumn(name="region_name", type="TEXT", description="区域名称", synonyms=["区域", "地区"]),
                    SchemaColumn(name="province", type="TEXT", description="省份"),
                ],
            ),
            SchemaTable(
                name="dim_product",
                description="产品维度表",
                synonyms=["产品", "商品", "品类"],
                columns=[
                    SchemaColumn(name="product_id", type="TEXT", description="产品 ID", primary_key=True),
                    SchemaColumn(name="product_name", type="TEXT", description="产品名称", synonyms=["产品", "商品"]),
                    SchemaColumn(name="category", type="TEXT", description="产品品类", synonyms=["品类"]),
                ],
            ),
        ]

    def _build_metrics(self) -> list[Metric]:
        return [
            Metric(
                name="销售额",
                expression="SUM(o.pay_amount)",
                description="支付成功金额，status='paid'",
                synonyms=["销售额", "营收", "GMV", "收入", "支付金额"],
                base_table="dwd_sales_order",
            ),
            Metric(
                name="订单量",
                expression="COUNT(DISTINCT o.order_id)",
                description="去重订单数",
                synonyms=["订单量", "订单数", "单量"],
                base_table="dwd_sales_order",
            ),
            Metric(
                name="客单价",
                expression="ROUND(SUM(o.pay_amount) / COUNT(DISTINCT o.order_id), 2)",
                description="销售额 / 订单量",
                synonyms=["客单价", "平均订单金额"],
                base_table="dwd_sales_order",
            ),
        ]

    def _build_joins(self) -> list[JoinEdge]:
        return [
            JoinEdge(left_table="dwd_sales_order", left_column="region_id", right_table="dim_region", right_column="region_id"),
            JoinEdge(left_table="dwd_sales_order", left_column="product_id", right_table="dim_product", right_column="product_id"),
        ]

    def get_ddl(self, table_names: list[str], max_columns: int = 20) -> str:
        lines: list[str] = []
        for name in table_names:
            table = self.tables.get(name)
            if not table:
                continue
            lines.append(f"-- {table.name}: {table.description}")
            lines.append(f"CREATE TABLE {table.name} (")
            for column in table.columns[:max_columns]:
                lines.append(f"  {column.name} {column.type}, -- {column.description}")
            lines.append(");")
            lines.append("")
        return "\n".join(lines)

    def seed_sqlite(self, conn: sqlite3.Connection) -> None:
        conn.executescript(
            """
            CREATE TABLE dim_region (
                region_id TEXT PRIMARY KEY,
                region_name TEXT NOT NULL,
                province TEXT
            );
            CREATE TABLE dim_product (
                product_id TEXT PRIMARY KEY,
                product_name TEXT NOT NULL,
                category TEXT
            );
            CREATE TABLE dwd_sales_order (
                order_id TEXT PRIMARY KEY,
                order_date TEXT NOT NULL,
                region_id TEXT NOT NULL,
                product_id TEXT NOT NULL,
                channel TEXT NOT NULL,
                order_amount REAL NOT NULL,
                pay_amount REAL NOT NULL,
                status TEXT NOT NULL
            );
            """
        )

        regions = [
            ("r1", "华东", "上海"),
            ("r2", "华北", "北京"),
            ("r3", "华南", "广东"),
        ]
        products = [
            ("p1", "旗舰产品 A", "硬件"),
            ("p2", "标准产品 B", "硬件"),
            ("p3", "服务套餐 C", "服务"),
            ("p4", "增值服务 D", "服务"),
        ]
        conn.executemany("INSERT INTO dim_region VALUES (?, ?, ?)", regions)
        conn.executemany("INSERT INTO dim_product VALUES (?, ?, ?)", products)

        rows: list[tuple] = []
        months = recent_months(3)
        month_factors = {months[0]: 1.00, months[1]: 0.88, months[2]: 1.05}
        for month, factor in month_factors.items():
            for region_index, (region_id, _, _) in enumerate(regions):
                for product_index, (product_id, _, _) in enumerate(products):
                    for channel in ("线上", "线下"):
                        base = 1000 + region_index * 260 + product_index * 140 + (90 if channel == "线上" else 0)
                        amount = base * factor
                        if month == months[1] and region_id == "r1":
                            amount *= 0.66
                        if month == months[1] and region_id == "r2":
                            amount *= 1.18
                        amount = round(amount, 2)
                        order_id = f"{month}-{region_id}-{product_id}-{channel}"
                        rows.append((order_id, f"{month}-15", region_id, product_id, channel, amount, amount, "paid"))

        rows.append((f"refund-{months[1]}", f"{months[1]}-20", "r1", "p1", "线上", 500.0, 0.0, "refunded"))
        conn.executemany("INSERT INTO dwd_sales_order VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)
        conn.commit()
