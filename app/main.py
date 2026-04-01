from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException

from app import db
from app.models import QueryRequest, QueryResponse, StatsResponse
from app.nlp2sql import Nl2SqlError, nl_to_sql
from app.safety import normalize_sql, validate_select_only
from app.stats import stats_store


@asynccontextmanager
async def lifespan(_: FastAPI):
    with db.db_session() as conn:
        db.init_schema(conn)
        if not db.is_seeded(conn):
            db.seed(conn)
    yield


app = FastAPI(title="EdTech NLP-to-SQL Service", version="1.0.0", lifespan=lifespan)


def _execute_sql(sql: str) -> Any:
    with db.db_session() as conn:
        cur = conn.execute(sql)
        rows = cur.fetchall()

    # Scalar if it's a single value; else list[dict]
    if len(rows) == 1 and len(rows[0].keys()) == 1:
        return rows[0][0]
    return [dict(r) for r in rows]


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    try:
        sql = nl_to_sql(req.question)
    except Nl2SqlError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    try:
        validate_select_only(sql)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Unsafe SQL rejected: {e}") from e

    sql_norm = normalize_sql(sql)
    t0 = time.perf_counter()
    try:
        result = _execute_sql(sql_norm)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"SQL execution error: {e}") from e
    dt_ms = (time.perf_counter() - t0) * 1000.0

    stats_store.record(question=req.question, sql=sql_norm, execution_time_ms=dt_ms)
    return QueryResponse(sql=sql_norm, result=result, execution_time_ms=dt_ms)


@app.get("/stats", response_model=StatsResponse)
def stats() -> StatsResponse:
    snap = stats_store.snapshot()
    return StatsResponse(**snap)

