"""SQL safety guard ensuring only single read-only SELECT/WITH queries execute."""

from __future__ import annotations

import re

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|GRANT|REVOKE|ATTACH|DETACH|PRAGMA|EXEC|CALL)\b",
    flags=re.IGNORECASE,
)


class UnsafeQueryError(ValueError):
    pass


def validate_readonly_sql(sql: str) -> str:
    cleaned = sql.strip()
    if not cleaned:
        raise UnsafeQueryError("Generated query is empty.")
    stripped_no_trailing = cleaned.rstrip(";").strip()
    if ";" in stripped_no_trailing:
        raise UnsafeQueryError("Multiple SQL statements are not permitted.")
    if "--" in stripped_no_trailing or "/*" in stripped_no_trailing:
        raise UnsafeQueryError("SQL comments are not permitted.")
    first_word = stripped_no_trailing.split(maxsplit=1)[0].upper()
    if first_word not in {"SELECT", "WITH"}:
        raise UnsafeQueryError("Only read-only SELECT or WITH queries are permitted.")
    if FORBIDDEN_KEYWORDS.search(stripped_no_trailing):
        raise UnsafeQueryError("Query contains disallowed write or administrative keywords.")
    return stripped_no_trailing
