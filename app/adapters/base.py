"""Abstract database adapter defining the layered multi-database contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TableSchema:
    name: str
    columns: list[dict[str, str]]


@dataclass(frozen=True)
class QueryResult:
    columns: list[str]
    rows: list[dict[str, Any]]
    row_count: int


class DatabaseAdapter(ABC):
    dialect: str

    @abstractmethod
    def introspect_schema(self) -> list[TableSchema]:
        """Return tables and column definitions."""

    @abstractmethod
    def execute_readonly(self, sql: str, limit: int = 100) -> QueryResult:
        """Execute a validated read-only query and return structured rows."""
