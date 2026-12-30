"""Layered database chat service orchestrating translation, validation, execution, and history."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.adapters.base import DatabaseAdapter
from app.services.nl_translator import summarize_result, translate_question_to_sql
from app.services.safety import validate_readonly_sql


class DatabaseChatService:
    def __init__(self, adapter: DatabaseAdapter) -> None:
        self.adapter = adapter
        self.history: list[dict[str, Any]] = []

    def get_schema(self) -> dict[str, Any]:
        tables = self.adapter.introspect_schema()
        return {
            "dialect": self.adapter.dialect,
            "tables": [{"name": t.name, "columns": t.columns} for t in tables],
        }

    def ask(self, question: str, limit: int = 100) -> dict[str, Any]:
        schemas = self.adapter.introspect_schema()
        raw_sql = translate_question_to_sql(question, schemas, dialect=self.adapter.dialect)
        safe_sql = validate_readonly_sql(raw_sql)
        result = self.adapter.execute_readonly(safe_sql, limit=limit)
        answer = summarize_result(question, result)
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "dialect": self.adapter.dialect,
            "question": question,
            "sql": safe_sql,
            "answer": answer,
            "columns": result.columns,
            "rows": result.rows,
            "row_count": result.row_count,
        }
        self.history.append(entry)
        return entry

    def run_sql(self, sql: str, limit: int = 100) -> dict[str, Any]:
        safe_sql = validate_readonly_sql(sql)
        result = self.adapter.execute_readonly(safe_sql, limit=limit)
        return {
            "sql": safe_sql,
            "answer": summarize_result("Custom SQL query", result),
            "columns": result.columns,
            "rows": result.rows,
            "row_count": result.row_count,
        }
