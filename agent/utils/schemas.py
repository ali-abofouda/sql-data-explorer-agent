"""Pydantic data contracts for tool inputs and structured SQL responses."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DescribeTableInput(BaseModel):
    """Input schema for inspecting a single SQLite table."""

    table_name: str = Field(
        ...,
        min_length=1,
        description="Exact SQLite table name to inspect (e.g. 'orders').",
    )


class RunSqlInput(BaseModel):
    """Input schema for executing a read-only SQL query."""

    query: str = Field(
        ...,
        min_length=6,
        description="A single read-only SQLite SELECT or WITH query.",
    )


class ColumnInfo(BaseModel):
    """Metadata describing a single table column."""

    name: str
    type: str
    nullable: bool
    primary_key: bool


class SqlQueryResult(BaseModel):
    """Structured result returned by read-only SQL execution."""

    row_count: int = Field(ge=0)
    rows: list[dict[str, Any]] = Field(default_factory=list)
