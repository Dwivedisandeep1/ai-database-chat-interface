"""Natural-language-to-SQL translator and plain-English result summarizer."""

from __future__ import annotations

import json
import os
import urllib.request

from app.adapters.base import QueryResult, TableSchema


def format_schema_prompt(schemas: list[TableSchema]) -> str:
    lines: list[str] = []
    for table in schemas:
        col_list = ", ".join(f"{c['name']} ({c['type']})" for c in table.columns)
        lines.append(f"- {table.name}: {col_list}")
    return "\n".join(lines)


def _call_llm_for_sql(question: str, schemas: list[TableSchema], dialect: str) -> str | None:
    api_url = os.getenv("LLM_API_URL", "")
    api_key = os.getenv("LLM_API_KEY", "")
    model = os.getenv("LLM_MODEL", "default-model")
    if not api_url or not api_key:
        return None
    prompt = (
        f"Convert this question into a single read-only {dialect} SELECT query. "
        "Return SQL only, with no markdown fences.\n\n"
        f"Schema:\n{format_schema_prompt(schemas)}\n\n"
        f"Question: {question}"
    )
    payload = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        sql = str(data["choices"][0]["message"]["content"]).strip()
        return sql.strip("`").removeprefix("sql").strip()
    except Exception:
        return None


def translate_question_to_sql(question: str, schemas: list[TableSchema], dialect: str = "sqlite") -> str:
    llm_sql = _call_llm_for_sql(question, schemas, dialect)
    if llm_sql:
        return llm_sql

    q = question.lower()
    table_names = {t.name.lower(): t for t in schemas}

    # Commerce-aware rules for rich out-of-the-box demos.
    if "customers" in table_names and "orders" in table_names:
        if "revenue" in q and ("region" in q or "by region" in q):
            return (
                "SELECT c.region, ROUND(SUM(o.amount), 2) AS total_revenue, COUNT(o.id) AS order_count "
                "FROM orders o JOIN customers c ON c.id = o.customer_id "
                "WHERE o.status = 'completed' GROUP BY c.region ORDER BY total_revenue DESC"
            )
        if "top" in q and "customer" in q:
            return (
                "SELECT c.name, c.tier, ROUND(SUM(o.amount), 2) AS total_spent "
                "FROM orders o JOIN customers c ON c.id = o.customer_id "
                "WHERE o.status = 'completed' GROUP BY c.id ORDER BY total_spent DESC LIMIT 5"
            )
        if "total revenue" in q or ("total" in q and ("sales" in q or "orders" in q or "amount" in q)):
            return (
                "SELECT ROUND(SUM(amount), 2) AS total_revenue, COUNT(*) AS completed_orders "
                "FROM orders WHERE status = 'completed'"
            )
        if "pending" in q:
            return "SELECT id, customer_id, product, amount, created_at FROM orders WHERE status = 'pending'"
        if "refund" in q:
            return "SELECT id, customer_id, product, amount, created_at FROM orders WHERE status = 'refunded'"
        if "how many" in q and "customer" in q:
            return "SELECT COUNT(*) AS customer_count FROM customers"
        if "how many" in q and "order" in q:
            return "SELECT COUNT(*) AS order_count FROM orders"
        if "product" in q and ("revenue" in q or "breakdown" in q or "by product" in q):
            return (
                "SELECT product, COUNT(*) AS order_count, ROUND(SUM(amount), 2) AS revenue "
                "FROM orders GROUP BY product ORDER BY revenue DESC"
            )

    # Generic fallback matching any mentioned table name.
    for name in table_names:
        if name in q or name.rstrip("s") in q:
            if "how many" in q or "count" in q:
                return f"SELECT COUNT(*) AS row_count FROM {name}"
            return f"SELECT * FROM {name} LIMIT 25"

    if schemas:
        first_table = schemas[0].name
        return f"SELECT * FROM {first_table} LIMIT 25"
    raise ValueError("No tables found in the connected database.")


def summarize_result(question: str, result: QueryResult) -> str:
    if result.row_count == 0:
        return f"No records matched your question: '{question}'."
    if result.row_count == 1 and len(result.columns) <= 3:
        parts = [f"{col.replace('_', ' ')}: {val}" for col, val in result.rows[0].items()]
        return "Result — " + ", ".join(parts) + "."
    preview_items: list[str] = []
    for row in result.rows[:3]:
        first_two = [f"{k}={v}" for k, v in list(row.items())[:2]]
        preview_items.append(", ".join(first_two))
    suffix = " ..." if result.row_count > 3 else ""
    return f"Found {result.row_count} row(s). Top results: " + " | ".join(preview_items) + suffix
