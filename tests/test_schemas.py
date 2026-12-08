"""Unit tests for Pydantic tool input and output schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agent.utils.schemas import DescribeTableInput, RunSqlInput, SqlQueryResult


def test_tool_input_schemas_enforce_min_length() -> None:
    with pytest.raises(ValidationError):
        DescribeTableInput(table_name="")
    with pytest.raises(ValidationError):
        RunSqlInput(query="hi")

    valid_sql = RunSqlInput(query="SELECT * FROM orders")
    assert valid_sql.query == "SELECT * FROM orders"


def test_sql_query_result_schema() -> None:
    res = SqlQueryResult(row_count=1, rows=[{"id": 1}])
    assert res.model_dump() == {"row_count": 1, "rows": [{"id": 1}]}
