# AI-Powered Database Chat Interface

Natural-language database query interface converting plain-English questions into validated read-only queries and returning human-readable summaries across multiple database backends via a layered adapter architecture.

## Architecture

```mermaid
flowchart TB
    UI["Web Chat UI / REST API"] --> CS["DatabaseChatService"]
    CS --> NL["NL-to-SQL Translator\n(HTTP LLM or local engine)"]
    CS --> SG["Read-Only SQL Safety Guard"]
    CS --> SM["Plain-English Summarizer"]
    CS --> AD["DatabaseAdapter Interface"]
    AD --> SQ["SQLite Adapter (default demo)"]
    AD --> PG["PostgreSQL Adapter"]
    AD --> MY["MySQL Adapter"]
```

## Key Features

- **Layered Database Adapters:** Swap between SQLite, PostgreSQL, and MySQL behind the shared `DatabaseAdapter` contract.
- **Schema Introspection:** Automatically discovers tables and columns to ground query translation.
- **Read-Only Safety Guard:** Rejects mutating keywords, SQL comments, and multi-statement injection attempts before execution.
- **Plain-English Answers:** Returns the generated SQL, tabular results, and a concise narrative summary.
- **Offline Demo Mode:** Ships with a seeded SQLite commerce dataset (`customers` and `orders`) and optional external LLM endpoint support.

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Open `http://localhost:8000` to chat with the demo database.

## Core Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/schema` | Inspect connected database tables and columns |
| `POST` | `/api/chat` | Translate a natural-language question, execute safely, and summarize |
| `POST` | `/api/sql` | Execute a validated read-only SQL query directly |
| `GET` | `/api/history` | Retrieve query history for the current session |

## Testing

```bash
pytest -v
```

## License

MIT — Copyright (c) 2026 Sandeep Dwivedi.
