from __future__ import annotations

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=10_000)


class QueryResponse(BaseModel):
    sql: str
    result: object
    execution_time_ms: float


class StatsResponse(BaseModel):
    total_queries: int
    common_keywords: list[dict[str, object]]
    slowest_query: dict[str, object] | None

