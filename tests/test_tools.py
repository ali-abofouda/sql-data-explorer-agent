"""Unit tests for LangGraph SQL exploration and self-correction tools."""

from __future__ import annotations

from pathlib import Path

import pytest

from sql_explorer.utils.db import ensure_sample_db
from sql_explorer.utils.tools import build_sql_tools


@pytest.fixture()
def sample_db(tmp_path: Path) -> Path:
    return ensure_sample_db(tmp_path / "test_store.db")


def test_sql_tools_schema_discovery_and_self_correction(sample_db: Path) -> None:
    tools = {t.name: t for t in build_sql_tools(sample_db)}

    tables = tools["list_tables"].invoke({})
    assert tables == ["customers", "order_items", "orders", "products"]

    desc = tools["describe_table"].invoke({"table_name": "products"})
    assert desc["table"] == "products"
    assert any(col["name"] == "unit_price" for col in desc["columns"])
    assert len(desc["sample_rows"]) == 3

    err_res = tools["run_readonly_sql"].invoke({"query": "SELECT non_existent FROM products"})
    assert "error" in err_res

    blocked_res = tools["run_readonly_sql"].invoke({"query": "DELETE FROM products"})
    assert "error" in blocked_res
