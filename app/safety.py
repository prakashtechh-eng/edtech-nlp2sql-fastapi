from __future__ import annotations

import re


FORBIDDEN = re.compile(
    r"\b(DELETE|DROP|UPDATE|INSERT|ALTER|TRUNCATE|REPLACE|CREATE|ATTACH|DETACH|PRAGMA)\b",
    flags=re.IGNORECASE,
)


def validate_select_only(sql: str) -> None:
    s = sql.strip()
    if not s:
        raise ValueError("Empty SQL")

    # Disallow multi-statement.
    if ";" in s:
        raise ValueError("Only single SELECT statements are allowed (no ';').")

    if not re.match(r"(?is)^\s*SELECT\b", s):
        raise ValueError("Only SELECT queries are allowed.")

    if FORBIDDEN.search(s):
        raise ValueError("Forbidden SQL keyword detected.")


def normalize_sql(sql: str) -> str:
    # Slight normalization for display/logging/stats.
    return re.sub(r"\s+", " ", sql.strip())

