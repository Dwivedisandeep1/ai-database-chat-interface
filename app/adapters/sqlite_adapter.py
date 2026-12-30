"""SQLite database adapter with optional sample commerce schema seeding."""

from __future__ import annotations

import os
import sqlite3
from typing import Any

from app.adapters.base import DatabaseAdapter, QueryResult, TableSchema


class SQLiteAdapter(DatabaseAdapter):
    dialect = "sqlite"

    def __init__(self, path: str = "data/sample_commerce.db", seed_demo: bool = True) -> None:
        self.path = path
        if path != ":memory:":
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        if seed_demo:
            self._seed_if_empty()

    def _seed_if_empty(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                region TEXT NOT NULL,
                tier TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                product TEXT NOT NULL,
                amount REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            );
            """
        )
        count = self._conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if count == 0:
            self._conn.executemany(
                "INSERT INTO customers (id, name, region, tier) VALUES (?, ?, ?, ?)",
                [
                    (1, "Aarav Mehta", "West", "enterprise"),
                    (2, "Priya Nair", "South", "growth"),
                    (3, "Rohan Kulkarni", "North", "enterprise"),
                    (4, "Maya Iyer", "East", "starter"),
                    (5, "Vikram Rao", "South", "growth"),
                ],
            )
            self._conn.executemany(
                "INSERT INTO orders (id, customer_id, product, amount, status, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (101, 1, "Analytics Suite", 4200.0, "completed", "2026-01-12"),
                    (102, 2, "Automation Pro", 1800.0, "completed", "2026-01-18"),
                    (103, 3, "Analytics Suite", 5600.0, "completed", "2026-02-02"),
                    (104, 1, "Connector Pack", 950.0, "pending", "2026-02-11"),
                    (105, 4, "Starter Workspace", 450.0, "completed", "2026-02-19"),
                    (106, 5, "Automation Pro", 2100.0, "completed", "2026-03-04"),
                    (107, 3, "Connector Pack", 1250.0, "refunded", "2026-03-09"),
                ],
            )
            self._conn.commit()

    def introspect_schema(self) -> list[TableSchema]:
        tables = self._conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        schemas: list[TableSchema] = []
        for row in tables:
            name = row["name"]
            cols = self._conn.execute(f"PRAGMA table_info({name})").fetchall()
            schemas.append(
                TableSchema(
                    name=name,
                    columns=[{"name": c["name"], "type": c["type"] or "TEXT"} for c in cols],
                )
            )
        return schemas

    def execute_readonly(self, sql: str, limit: int = 100) -> QueryResult:
        cursor = self._conn.execute(sql)
        cols = [desc[0] for desc in (cursor.description or [])]
        fetched = cursor.fetchmany(limit)
        rows: list[dict[str, Any]] = [dict(zip(cols, r)) for r in fetched]
        return QueryResult(columns=cols, rows=rows, row_count=len(rows))
