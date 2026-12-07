"""Unit tests for SQLite sample generation and read-only SQL guardrails."""

from __future__ import annotations

from pathlib import Path

import pytest

from sql_explorer.utils.db import ensure_sample_db, execute_readonly_query, validate_readonly_sql


@pytest.fixture()
def sample_db(tmp_path: Path) -> Path:
    return ensure_sample_db(tmp_path / "test_store.db")


@pytest.mark.parametrize(
    "bad_query",
    [
        "",
        "DROP TABLE customers",
        "DELETE FROM orders WHERE order_id = 1001",
        "INSERT INTO customers VALUES (99, 'X', 'Y', '2026-01-01')",
        "UPDATE products SET unit_price = 0",
        "SELECT * FROM customers; DROP TABLE customers;",
        "PRAGMA table_info(customers)",
        "WITH x AS (SELECT 1) DELETE FROM orders",
    ],
)
def test_validate_readonly_sql_blocks_mutations(bad_query: str) -> None:
    with pytest.raises(ValueError):
        validate_readonly_sql(bad_query)


def test_execute_readonly_query_allows_select(sample_db: Path) -> None:
    rows = execute_readonly_query(
        sample_db, "SELECT customer_id, name FROM customers ORDER BY customer_id"
    )
    assert len(rows) == 5
    assert rows[0]["name"] == "Ahmed Hassan"
