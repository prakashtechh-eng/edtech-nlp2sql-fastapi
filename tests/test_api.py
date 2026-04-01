from fastapi.testclient import TestClient

from app.main import app


def test_query_endpoint_returns_sql_and_result():
    # Use context manager so FastAPI lifespan runs (DB init + seed).
    with TestClient(app) as client:
        r = client.post("/query", json={"question": "How many students enrolled in Python courses in 2024?"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "sql" in data and "result" in data and "execution_time_ms" in data


def test_stats_endpoint_works():
    with TestClient(app) as client:
        client.post("/query", json={"question": "How many students enrolled in Python courses in 2024?"})
        r = client.get("/stats")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["total_queries"] >= 1
        assert isinstance(data["common_keywords"], list)

