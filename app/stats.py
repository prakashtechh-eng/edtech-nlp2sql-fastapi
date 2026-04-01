from __future__ import annotations

import re
import threading
from collections import Counter
from dataclasses import dataclass


_WORD = re.compile(r"[a-zA-Z]{3,}")


@dataclass
class SlowestQuery:
    question: str
    sql: str
    execution_time_ms: float


class StatsStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._total = 0
        self._keywords: Counter[str] = Counter()
        self._slowest: SlowestQuery | None = None

    def record(self, *, question: str, sql: str, execution_time_ms: float) -> None:
        words = [w.lower() for w in _WORD.findall(question)]
        with self._lock:
            self._total += 1
            self._keywords.update(words)
            if self._slowest is None or execution_time_ms > self._slowest.execution_time_ms:
                self._slowest = SlowestQuery(question=question, sql=sql, execution_time_ms=execution_time_ms)

    def snapshot(self, *, top_k: int = 10) -> dict[str, object]:
        with self._lock:
            common = [{"keyword": k, "count": v} for k, v in self._keywords.most_common(top_k)]
            slowest = (
                None
                if self._slowest is None
                else {
                    "question": self._slowest.question,
                    "sql": self._slowest.sql,
                    "execution_time_ms": self._slowest.execution_time_ms,
                }
            )
            return {"total_queries": self._total, "common_keywords": common, "slowest_query": slowest}


stats_store = StatsStore()

