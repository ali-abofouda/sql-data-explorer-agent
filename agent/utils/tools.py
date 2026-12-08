"""LangGraph tools for schema discovery and safe read-only SQL execution."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from langchain_core.tools import tool

from agent.utils.db import execute_readonly_query
from agent.utils.schemas import (
    ColumnInfo,
    DescribeTableInput,
    RunSqlInput,
    SqlQueryResult,
)


def build_sql_tools(db_path: Path) -> list[Any]:
    """Create SQLite exploration tools bound to a specific database file."""

    @tool
    def list_tables() -> list[str]:
        """List all user table names available in the SQLite database."""
        rows = execute_readonly_query(
            db_path,
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name",
        )
        return [row["name"] for row in rows]

    @tool(args_schema=DescribeTableInput)
    def describe_table(table_name: str) -> dict[str, Any]:
        """Return column names, types, primary keys, and 3 sample rows for a given table."""
        if not table_name.isidentifier():
            return {"error": f"Invalid table name: '{table_name}'."}

        uri = f"file:{db_path.resolve()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        try:
            cols = [
                ColumnInfo(
                    name=row["name"],
                    type=row["type"],
                    nullable=not bool(row["notnull"]),
                    primary_key=bool(row["pk"]),
                ).model_dump()
                for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()
            ]
            if not cols:
                return {"error": f"Table '{table_name}' does not exist."}
            sample_rows = [
                dict(r)
                for r in conn.execute(f"SELECT * FROM {table_name} LIMIT 3").fetchall()
            ]
            return {"table": table_name, "columns": cols, "sample_rows": sample_rows}
        finally:
            conn.close()

    @tool(args_schema=RunSqlInput)
    def run_readonly_sql(query: str) -> dict[str, Any]:
        """Execute a single read-only SELECT or WITH SQL query and return up to 50 rows.

        If the query fails, read the returned error message and fix the SQL syntax or column names.
        """
        try:
            rows = execute_readonly_query(db_path, query, max_rows=50)
            return SqlQueryResult(row_count=len(rows), rows=rows).model_dump()
        except (ValueError, sqlite3.Error) as exc:
            return {"error": str(exc)}

    @tool
    def get_database_schema() -> dict[str, Any]:
        """Return all user tables and their columns in one call for fast schema discovery."""
        tables = list_tables.invoke({})
        schema: dict[str, Any] = {}
        uri = f"file:{db_path.resolve()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row
        try:
            for table in tables:
                if table.isidentifier():
                    schema[table] = [
                        {"name": r["name"], "type": r["type"], "pk": bool(r["pk"])}
                        for r in conn.execute(f"PRAGMA table_info({table})").fetchall()
                    ]
        finally:
            conn.close()
        return schema

    return [get_database_schema, list_tables, describe_table, run_readonly_sql]
