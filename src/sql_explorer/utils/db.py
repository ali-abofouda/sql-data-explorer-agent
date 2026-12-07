"""Read-only SQLite helper and sample dataset generator."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent.parent.parent / "data" / "ecommerce.db"


def ensure_sample_db(db_path: Path = DEFAULT_DB_PATH) -> Path:
    """Create a realistic sample e-commerce SQLite database if it does not exist."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        return db_path

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE customers (
                customer_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                city TEXT NOT NULL,
                signup_date TEXT NOT NULL
            );

            CREATE TABLE products (
                product_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                unit_price REAL NOT NULL
            );

            CREATE TABLE orders (
                order_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                order_date TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
            );

            CREATE TABLE order_items (
                item_id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(order_id),
                FOREIGN KEY (product_id) REFERENCES products(product_id)
            );
            """
        )

        cur.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?)",
            [
                (1, "Ahmed Hassan", "Cairo", "2026-01-10"),
                (2, "Sara Ali", "Alexandria", "2026-02-14"),
                (3, "Omar Khaled", "Giza", "2026-03-05"),
                (4, "Nourhan Tarek", "Cairo", "2026-04-18"),
                (5, "Youssef Adel", "Mansoura", "2026-05-22"),
            ],
        )

        cur.executemany(
            "INSERT INTO products VALUES (?, ?, ?, ?)",
            [
                (101, "Mechanical Keyboard", "Peripherals", 2400.0),
                (102, "Wireless Mouse", "Peripherals", 950.0),
                (103, "27-inch 4K Monitor", "Displays", 14500.0),
                (104, "USB-C Hub", "Accessories", 780.0),
                (105, "Noise Cancelling Headphones", "Audio", 5200.0),
            ],
        )

        cur.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?)",
            [
                (1001, 1, "2026-08-02", "completed"),
                (1002, 2, "2026-08-15", "completed"),
                (1003, 1, "2026-09-01", "completed"),
                (1004, 3, "2026-09-12", "cancelled"),
                (1005, 4, "2026-10-03", "completed"),
                (1006, 5, "2026-10-19", "completed"),
                (1007, 2, "2026-11-05", "completed"),
            ],
        )

        cur.executemany(
            "INSERT INTO order_items VALUES (?, ?, ?, ?)",
            [
                (1, 1001, 101, 1),
                (2, 1001, 102, 2),
                (3, 1002, 103, 1),
                (4, 1003, 105, 1),
                (5, 1003, 104, 2),
                (6, 1004, 103, 1),
                (7, 1005, 101, 2),
                (8, 1005, 104, 1),
                (9, 1006, 105, 2),
                (10, 1007, 102, 3),
            ],
        )
        conn.commit()
    finally:
        conn.close()
    return db_path


def validate_readonly_sql(query: str) -> str:
    """Ensure the SQL query is a single read-only SELECT/WITH statement."""
    cleaned = query.strip().rstrip(";").strip()
    if not cleaned:
        raise ValueError("SQL query must not be empty.")
    if ";" in cleaned:
        raise ValueError("Multiple SQL statements are not allowed.")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        raise ValueError("Only read-only SELECT or WITH queries are permitted.")
    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        raise ValueError("Mutating or administrative SQL keywords are blocked.")
    return cleaned


def execute_readonly_query(
    db_path: Path, query: str, max_rows: int = 50
) -> list[dict[str, Any]]:
    """Execute a validated read-only SQL query and return rows as dicts."""
    safe_sql = validate_readonly_sql(query)
    uri = f"file:{db_path.resolve()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(safe_sql)
        rows = cur.fetchmany(max_rows)
        return [dict(row) for row in rows]
    finally:
        conn.close()
