# University Knowledge Assistant

A minimal backend foundation for a future educational knowledge assistant. This setup currently includes a FastAPI health endpoint and local PostgreSQL (with pgvector available) and Redis infrastructure. RAG, authentication, and model integrations are intentionally out of scope.

## Project structure

- `backend/app/main.py` — FastAPI application and `GET /health` endpoint.
- `backend/tests/test_health.py` — pytest coverage for the health endpoint.
- `backend/requirements.txt` — Python runtime and test dependencies.
- `docker-compose.yml` — PostgreSQL 16 with pgvector and Redis 7, with persistent volumes and health checks.
- `.env.example` — local environment variable template; copy it to `.env` and replace the sample passwords.
- `.gitignore` — excludes local secrets, virtual environments, and generated Python/test files.

The API runs directly on Windows for straightforward local development, while Docker Compose runs only the data services. Credentials are supplied through `.env` and are not committed.

## Prerequisites

- Python 3.12
- Docker Desktop with Docker Compose

## Start on Windows (PowerShell)

From the project root:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace both sample passwords with local values. Then start the infrastructure:

```powershell
docker compose up -d
docker compose ps
```

Create a virtual environment, install dependencies, and run the API:

```powershell
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
uvicorn app.main:app --app-dir backend --reload
```

Open <http://127.0.0.1:8000/health>; the response should be `{"status":"ok"}`. Interactive API documentation is at <http://127.0.0.1:8000/docs>.

To stop the services while preserving their data, run `docker compose down`. To remove the local database/cache data too, run `docker compose down -v`.

## Run tests

With the virtual environment activated:

```powershell
python -m pytest backend\tests
```


# Project piplene

1. Извлечь текст из PDF/DOCX.
2. Разбить текст на chunks.
3. Сохранить chunks в PostgreSQL.
4. Сгенерировать embeddings через Ollama.
5. Сохранить embeddings в pgvector.
6. Перевести документ в статус processed.