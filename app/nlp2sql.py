from __future__ import annotations

import re


class Nl2SqlError(ValueError):
    pass


_YEAR = re.compile(r"\b(20\d{2})\b")


def _extract_year(question: str) -> str | None:
    m = _YEAR.search(question)
    return m.group(1) if m else None


def _extract_course_term(question: str) -> str | None:
    q = question.lower()
    # Try to catch phrases like "python courses", "sql course", etc.
    for term in ["python", "sql", "math", "english", "machine learning", "ml"]:
        if term in q:
            return term
    return None


def nl_to_sql(question: str) -> str:
    q = question.strip()
    if not q:
        raise Nl2SqlError("Question is empty.")

    ql = q.lower()
    year = _extract_year(ql)
    course_term = _extract_course_term(ql)

    # Template 1: "How many students enrolled in <X> courses in <YEAR>?"
    if ("how many" in ql or "count" in ql) and "enroll" in ql and ("student" in ql or "students" in ql):
        where = []
        if course_term:
            where.append("(c.name LIKE :course_like OR c.category LIKE :course_like)")
        if year:
            where.append("strftime('%Y', e.enrolled_at) = :year")

        where_sql = ("WHERE " + " AND ".join(where)) if where else ""

        # Return SQL with named params pattern encoded as comments (we'll bind in executor).
        # To keep the assignment simple, we embed literals safely in executor rather than exposing params here.
        sql = f"""
        SELECT COUNT(DISTINCT s.id) AS count
        FROM students s
        JOIN enrollments e ON e.student_id = s.id
        JOIN courses c ON c.id = e.course_id
        {where_sql}
        """.strip()
        return _inline_params(sql, course_term=course_term, year=year)

    # Template 2: list students enrolled in a course term (optionally year)
    if ("list" in ql or "show" in ql) and "student" in ql and "enroll" in ql:
        where = []
        if course_term:
            where.append("(c.name LIKE :course_like OR c.category LIKE :course_like)")
        if year:
            where.append("strftime('%Y', e.enrolled_at) = :year")
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        sql = f"""
        SELECT DISTINCT s.id, s.name, s.grade
        FROM students s
        JOIN enrollments e ON e.student_id = s.id
        JOIN courses c ON c.id = e.course_id
        {where_sql}
        ORDER BY s.id
        """.strip()
        return _inline_params(sql, course_term=course_term, year=year)

    # Template 3: top courses by enrollments (optionally year)
    if ("top" in ql or "most" in ql) and "course" in ql and ("enroll" in ql or "enrollment" in ql):
        where = []
        if year:
            where.append("strftime('%Y', e.enrolled_at) = :year")
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        sql = f"""
        SELECT c.id, c.name, c.category, COUNT(*) AS enrollments
        FROM courses c
        JOIN enrollments e ON e.course_id = c.id
        {where_sql}
        GROUP BY c.id, c.name, c.category
        ORDER BY enrollments DESC, c.id ASC
        LIMIT 5
        """.strip()
        return _inline_params(sql, course_term=None, year=year)

    raise Nl2SqlError(
        "Unsupported question. Try queries like: "
        "'How many students enrolled in Python courses in 2024?' or "
        "'List students enrolled in SQL in 2024' or "
        "'Top courses by enrollments in 2024'."
    )


def _inline_params(sql: str, *, course_term: str | None, year: str | None) -> str:
    # We keep SQL as a single string with literal values safely escaped (limited surface area).
    # SQLite uses ' for strings; we escape by doubling.
    out = sql
    if ":course_like" in out:
        if not course_term:
            # If param referenced but missing, remove condition by replacing with always true.
            out = out.replace("(c.name LIKE :course_like OR c.category LIKE :course_like)", "1=1")
        else:
            like = f"%{course_term}%".replace("'", "''")
            out = out.replace(":course_like", f"'{like}'")
    if ":year" in out:
        if not year:
            out = out.replace("strftime('%Y', e.enrolled_at) = :year", "1=1")
        else:
            y = year.replace("'", "''")
            out = out.replace(":year", f"'{y}'")
    return re.sub(r"\s+", " ", out).strip()

