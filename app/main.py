"""FastAPI entrypoint for the AI-Powered Database Chat Interface."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.adapters.base import DatabaseAdapter
from app.adapters.sql_adapters import PostgresAdapter
from app.adapters.sqlite_adapter import SQLiteAdapter
from app.services.chat_service import DatabaseChatService
from app.services.safety import UnsafeQueryError


def _build_adapter() -> DatabaseAdapter:
    db_type = os.getenv("DB_TYPE", "sqlite").lower()
    if db_type == "postgresql":
        return PostgresAdapter(os.environ["DATABASE_URL"])
    return SQLiteAdapter(os.getenv("DATABASE_PATH", "data/sample_commerce.db"), seed_demo=True)


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)
    limit: int = Field(default=50, ge=1, le=500)


class SQLRequest(BaseModel):
    sql: str = Field(..., min_length=6, max_length=2000)
    limit: int = Field(default=50, ge=1, le=500)


service = DatabaseChatService(_build_adapter())
app = FastAPI(
    title="AI-Powered Database Chat Interface",
    description="Ask questions about databases in plain English through a safe layered adapter architecture.",
    version="1.0.0",
)

STATIC_INDEX = Path(__file__).parent / "static" / "index.html"


@app.get("/")
def home() -> FileResponse:
    return FileResponse(STATIC_INDEX)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "dialect": service.adapter.dialect}


@app.get("/api/schema")
def get_schema() -> dict:
    return service.get_schema()


@app.post("/api/chat")
def chat(payload: ChatRequest) -> dict:
    try:
        return service.ask(payload.question, limit=payload.limit)
    except UnsafeQueryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/sql")
def execute_sql(payload: SQLRequest) -> dict:
    try:
        return service.run_sql(payload.sql, limit=payload.limit)
    except UnsafeQueryError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/history")
def history() -> list[dict]:
    return service.history
