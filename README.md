# EdTech AI: NLP-to-SQL Backend (FastAPI)

AI-powered backend service that converts **natural language questions** into **SQL (SELECT-only)** and answers them from an EdTech SQLite database.

## Features
- **SQLite schema + seed data** (students, courses, enrollments)
- **POST `/query`**: natural language → generated SQL → execute → return result + execution time
- **GET `/stats`**: total queries, common keywords, slowest query
- **Safety**: rejects non-SELECT queries and common dangerous keywords
- **Tests**: pytest unit tests for NLP2SQL + API endpoints
- **Dockerfile** + **Kubernetes Pod YAML** with resource limits

## Setup (Local)

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API will auto-create and seed `edtech.db` in the project directory on first run.

## API Usage

### POST `/query`

Request:

```bash
curl -X POST http://127.0.0.1:8000/query ^
  -H "Content-Type: application/json" ^
  -d "{\"question\":\"How many students enrolled in Python courses in 2024?\"}"
```

Response (example):
- `sql`: generated SQL
- `result`: scalar (for single-value queries) or `list[object]`
- `execution_time_ms`: execution duration

### GET `/stats`

```bash
curl http://127.0.0.1:8000/stats
```

## NLP→SQL Approach (This Implementation)

This submission uses a **rule-based** NLP→SQL implementation (`app/nlp2sql.py`) with a few practical templates:
- Count students enrolled in a course term and/or year
- List students enrolled in a course term and/or year
- Top courses by enrollments (optionally in a year)

## Limitations
- Only supports a small set of question patterns (by design for a short take-home).
- Only supports **SQLite** functions (e.g., `strftime` for year filtering).
- SQL safety validation is intentionally strict: **no semicolons** and **SELECT-only**.

## Run Tests

```bash
pytest -q
```

## Docker

```bash
docker build -t edtech-nlp2sql:latest .
docker run --rm -p 8000:8000 edtech-nlp2sql:latest
```

## Kubernetes

Apply the pod definition:

```bash
kubectl apply -f k8s-pod.yaml
kubectl port-forward pod/edtech-nlp2sql 8000:8000
```

## Task 2 (Python Internals + DSA)
See `TASK2.md`.

