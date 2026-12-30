"""Tests for SQL safety validation, NL-to-SQL translation, and SQLite execution."""

from __future__ import annotations

import pytest

from app.adapters.sqlite_adapter import SQLiteAdapter
from app.services.chat_service import DatabaseChatService
from app.services.safety import UnsafeQueryError, validate_readonly_sql


def test_safety_validator_blocks_mutations_and_injection() -> None:
    assert validate_readonly_sql("SELECT * FROM customers;") == "SELECT * FROM customers"
    with pytest.raises(UnsafeQueryError):
        validate_readonly_sql("DROP TABLE customers")
    with pytest.raises(UnsafeQueryError):
        validate_readonly_sql("SELECT * FROM customers; DELETE FROM orders")
    with pytest.raises(UnsafeQueryError):
        validate_readonly_sql("SELECT * FROM customers -- comment")


def test_nl_chat_returns_sql_rows_and_plain_english_answer() -> None:
    svc = DatabaseChatService(SQLiteAdapter(":memory:", seed_demo=True))
    schema = svc.get_schema()
    names = {t["name"] for t in schema["tables"]}
    assert {"customers", "orders"} <= names

    res = svc.ask("Show total revenue by region")
    assert res["row_count"] == 4
    assert res["rows"][0]["region"] == "North"
    assert "Found 4 row(s)" in res["answer"]

    pending = svc.ask("Show pending orders")
    assert pending["row_count"] == 1
    assert pending["rows"][0]["product"] == "Connector Pack"
    assert len(svc.history) == 2
