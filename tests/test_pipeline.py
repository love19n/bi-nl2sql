from __future__ import annotations

from bi_nl2sql.catalog import SchemaCatalog
from bi_nl2sql.retrieval import SchemaRetriever
from bi_nl2sql.sql_pipeline import IntentParser, MockLLM, Sandbox, SQLValidator


def test_validator_rejects_delete() -> None:
    catalog = SchemaCatalog()
    validator = SQLValidator(catalog)
    result = validator.validate("DELETE FROM dwd_sales_order")
    assert result.ok is False
    assert result.error_type.value == "security_violation"


def test_validator_accepts_safe_query() -> None:
    catalog = SchemaCatalog()
    validator = SQLValidator(catalog)
    sql = (
        "SELECT r.region_name AS region, SUM(o.pay_amount) AS sales_amount "
        "FROM dwd_sales_order o JOIN dim_region r ON o.region_id = r.region_id "
        "WHERE o.status = 'paid' GROUP BY r.region_name ORDER BY sales_amount DESC LIMIT 100"
    )
    result = validator.validate(sql)
    assert result.ok is True, result.message


def test_retriever_finds_sales_tables() -> None:
    catalog = SchemaCatalog()
    parser = IntentParser(catalog)
    intent = parser.parse("上个月各区域销售额是多少？")
    retrieval = SchemaRetriever(catalog).retrieve("上个月各区域销售额是多少？", intent)
    assert "dwd_sales_order" in retrieval.tables
    assert "dim_region" in retrieval.tables


def test_end_to_end_pipeline() -> None:
    catalog = SchemaCatalog()
    parser = IntentParser(catalog)
    retriever = SchemaRetriever(catalog)
    llm = MockLLM(catalog)
    sandbox = Sandbox(catalog)

    question = "上个月各区域销售额是多少？"
    intent = parser.parse(question)
    retrieval = retriever.retrieve(question, intent)
    sql = llm.generate(question, intent, retrieval)
    validation = SQLValidator(catalog).validate(sql)
    assert validation.ok is True, validation.message

    result = sandbox.execute(sql)
    assert result["ok"] is True, result.get("error")
    assert result["columns"] == ["region", "sales_amount"]
    assert len(result["rows"]) >= 3
