"""PostgreSQL and MySQL adapters implementing the shared DatabaseAdapter contract."""

from __future__ import annotations

from typing import Any

from app.adapters.base import DatabaseAdapter, QueryResult, TableSchema


class PostgresAdapter(DatabaseAdapter):
    dialect = "postgresql"

    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def _connect(self) -> Any:
        try:
            import psycopg  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Install 'psycopg[binary]' to connect to PostgreSQL.") from exc
        return psycopg.connect(self.dsn)

    def introspect_schema(self) -> list[TableSchema]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT table_name, column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                    ORDER BY table_name, ordinal_position
                    """
                )
                grouped: dict[str, list[dict[str, str]]] = {}
                for table_name, col_name, data_type in cur.fetchall():
                    grouped.setdefault(table_name, []).append({"name": col_name, "type": data_type})
        return [TableSchema(name=name, columns=cols) for name, cols in grouped.items()]

    def execute_readonly(self, sql: str, limit: int = 100) -> QueryResult:
        with self._connect() as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            with conn.cursor() as cur:
                cur.execute(sql)
                cols = [desc.name for desc in (cur.description or [])]
                rows = [dict(zip(cols, r)) for r in cur.fetchmany(limit)]
        return QueryResult(columns=cols, rows=rows, row_count=len(rows))


class MySQLAdapter(DatabaseAdapter):
    dialect = "mysql"

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config

    def _connect(self) -> Any:
        try:
            import pymysql  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Install 'pymysql' to connect to MySQL.") from exc
        return pymysql.connect(**self.config)

    def introspect_schema(self) -> list[TableSchema]:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT table_name, column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = DATABASE()
                    ORDER BY table_name, ordinal_position
                    """
                )
                grouped: dict[str, list[dict[str, str]]] = {}
                for table_name, col_name, data_type in cur.fetchall():
                    grouped.setdefault(table_name, []).append({"name": col_name, "type": data_type})
        return [TableSchema(name=name, columns=cols) for name, cols in grouped.items()]

    def execute_readonly(self, sql: str, limit: int = 100) -> QueryResult:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
                cols = [desc[0] for desc in (cur.description or [])]
                rows = [dict(zip(cols, r)) for r in cur.fetchmany(limit)]
        return QueryResult(columns=cols, rows=rows, row_count=len(rows))
