# University Knowledge Assistant

An educational backend project for searching university documents with local AI models. The backend accepts PDF and DOCX files, extracts and chunks their text, creates embeddings with Ollama, and stores document chunks in PostgreSQL with pgvector.

**Current stage:** document upload, processing, embedding generation, and semantic search services are implemented. The application does not yet generate natural-language answers from search results.

## What it does today

- Exposes a FastAPI health check and a document upload endpoint.
- Accepts non-empty PDF and DOCX uploads up to 20 MB and stores files under `storage/uploads/`.
- Stores document metadata in PostgreSQL.
- Extracts text from PDF pages and DOCX paragraphs.
- Splits text into overlapping chunks while preferring paragraph, sentence, and word boundaries.
- Generates 768-dimensional embeddings with Ollama's `nomic-embed-text` model.
- Stores chunks and embeddings in PostgreSQL with pgvector.
- Provides a service that ranks chunks across documents by cosine distance.
- Defines a Celery task to process a document using Redis as broker and result backend.

The upload endpoint currently saves the file and creates its database record. It does not automatically enqueue the Celery task; the worker task can be dispatched manually during development.

## Technology

| Area | Technology |
|---|---|
| API | Python 3.12, FastAPI, Uvicorn |
| Database | PostgreSQL 16 with pgvector |
| ORM and migrations | SQLAlchemy 2.x, Alembic |
| Background processing | Celery, Redis |
| Document parsing | PyMuPDF, python-docx |
| Embeddings | Ollama, `nomic-embed-text` (768 dimensions) |
| Tests | pytest |
| Local infrastructure | Docker Compose |

`qwen3:4b` is the planned generation model. Answer generation is not implemented yet.

## Architecture

```text
Browser / API client
        |
        v
   FastAPI backend ----------------------> Local file storage
        |                                  storage/uploads/
        |
        +----> PostgreSQL + pgvector
        |      document metadata, chunks, embeddings
        |
        +----> Redis <---- Celery worker ----> Ollama
                 broker       extraction,         embeddings
                 and          chunking
                 results
```

Docker Compose starts PostgreSQL and Redis. FastAPI, Celery, and Ollama run separately on the Windows host during local development.

## Project layout

```text
.
├── backend/
│   ├── app/
│   │   ├── api/             # FastAPI routes, including document upload
│   │   ├── core/            # Settings and Celery configuration
│   │   ├── db/              # SQLAlchemy Base, engine, and session factory
│   │   ├── models/          # Document and DocumentChunk
│   │   ├── schemas/         # API response schemas
│   │   ├── services/        # Storage, extraction, chunking, embeddings, search
│   │   ├── tasks/           # Celery document processing task
│   │   └── main.py          # FastAPI application
│   ├── migrations/          # Alembic environment and schema revisions
│   ├── tests/               # Unit and API tests
│   ├── alembic.ini
│   └── requirements.txt
├── storage/uploads/         # Created when files are uploaded; ignored by Git
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── pyproject.toml
```

The repository root `requirements.txt` is the pinned development environment used by the setup steps below. `backend/requirements.txt` also lists backend dependencies with version ranges.

## Local setup on Windows

### Prerequisites

- Windows and PowerShell
- Python 3.12
- Docker Desktop with Docker Compose
- Ollama, when running document processing or embedding generation

### Configure environment variables

Run from the project root. The command below creates `.env` only if it does not already exist:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Edit `.env` and replace the sample PostgreSQL and Redis passwords with local values. Keep `.env` private and out of source control. The application reads it from the project root.

Important settings include:

| Variable | Purpose | Example/default |
|---|---|---|
| `POSTGRES_DB` | Database name | `university_assistant` |
| `POSTGRES_USER` | Database user | `university_user` |
| `POSTGRES_PASSWORD` | Database password | Set a local value |
| `POSTGRES_PORT` | Windows host port mapped to PostgreSQL's container port 5432 | `5433` |
| `REDIS_PASSWORD` | Redis password | Set a local value |
| `REDIS_PORT` | Redis host port | `6379` |
| `OLLAMA_BASE_URL` | Local Ollama URL | `http://localhost:11434` |
| `OLLAMA_EMBEDDING_MODEL` | Embedding model | `nomic-embed-text` |
| `OLLAMA_EMBEDDING_DIMENSION` | Expected vector size | `768` |
| `OLLAMA_TIMEOUT` | Embedding request timeout in seconds | `30` |

### Start PostgreSQL and Redis

```powershell
docker compose up -d
docker compose ps
```

PostgreSQL runs in the `pgvector/pgvector:pg16` image. With `POSTGRES_PORT=5433`, the host application connects to `localhost:5433`, while other containers use PostgreSQL's internal port `5432`. Redis is exposed on the configured host port and requires the configured password.

### Install Python dependencies

From the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Prepare the database schema

The PostgreSQL image includes pgvector, but the current Alembic revisions do not enable the extension automatically. Before applying migrations to a new database, connect once and enable it. With the example database settings:

```powershell
docker compose exec postgres psql -U university_user -d university_assistant
```

At the `psql` prompt:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
\q
```

If you changed `POSTGRES_USER` or `POSTGRES_DB`, use those values in the connection command. Then apply the existing schema migrations from the project root:

```powershell
python -m alembic -c backend/alembic.ini upgrade head
```

### Start the API

```powershell
uvicorn app.main:app --app-dir backend --reload
```

The API is available at <http://127.0.0.1:8000>. Open <http://127.0.0.1:8000/docs> to try the endpoints.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Returns `{"status":"ok"}` |
| `POST` | `/documents/upload` | Uploads a PDF or DOCX and creates a document record |

The upload endpoint validates the filename extension and file size, then saves the file and database record. It does not currently start processing automatically.

### Run a document processing worker

Ensure Ollama is running and the embedding model is available:

```powershell
ollama pull nomic-embed-text
```

In a separate PowerShell window, activate the virtual environment and start the worker from the `backend` directory:

```powershell
Set-Location backend
python -m celery -A app.core.celery_app:celery_app worker --loglevel=info --pool=solo
```

To process an uploaded document, dispatch its UUID from another terminal, replacing the example value:

```powershell
Set-Location backend
python -c "from app.tasks.document_tasks import process_document; result = process_document.delay('DOCUMENT_UUID'); print(result.id)"
```

The task marks the document as `processing`, extracts and chunks its text, creates embeddings, saves the results, and marks the document `processed`. On failure it attempts to mark the document `failed`.

### Run tests

From the project root with the virtual environment active:

```powershell
python -m pytest -v
```

The pytest configuration discovers tests under `backend/tests`. Unit tests use temporary files or mocks for storage, database sessions, and Ollama HTTP calls.

### Stop local infrastructure

```powershell
docker compose down
```

This stops the containers and preserves their data volumes. To also delete local PostgreSQL and Redis data, use `docker compose down -v`.

## Document pipeline

```text
PDF / DOCX upload
       |
       v
File stored + Document row created (status: uploaded)
       |
       |  Currently dispatched to Celery manually
       v
Text extraction -> chunking -> Ollama embeddings
       |
       v
DocumentChunk rows and vectors stored in PostgreSQL/pgvector
       |
       v
Document status: processed
```

Chunks use a default size of 500 characters and overlap of 50 characters. The chunker prefers paragraph, sentence, and word boundaries, and falls back to character boundaries for oversized words. These are initial settings and can be tuned as retrieval quality is evaluated.

The semantic search service embeds the query with the same Ollama embedding model and orders matching chunks by ascending cosine distance. A smaller cosine distance means the vectors are closer. Search currently covers all documents and is available as a backend service, not as an HTTP endpoint.

## Data model

### `Document`

Stores the uploaded filename, file type, processing status, creation timestamp, and local storage path. The status values currently used by processing are `uploaded`, `processing`, `processed`, and `failed`.

### `DocumentChunk`

Stores a document reference, chunk index, text, optional 768-dimensional embedding, and creation timestamp. A unique constraint prevents duplicate chunk indexes within one document. The document foreign key cascades deletes to its chunks.

## Current limitations and next steps

- Document upload does not automatically enqueue the Celery processing task.
- Semantic search has no API endpoint and does not yet filter by document ID.
- RAG prompt construction, generated answers, source citations, and insufficient-context handling are not implemented.
- Authentication, authorization, and per-document access control are not implemented.
- There is no frontend; the FastAPI docs page can be used to exercise the API.
- Extracted text assumes machine-readable documents. Scanned PDFs may require OCR.
- Files are stored locally; production storage, malware scanning, and stronger upload validation remain future work.

## Development principles

- Keep routes, business logic, database access, and background tasks in their respective layers.
- Add tests for new behavior and use mocks for external services where practical.
- Keep credentials in `.env`; do not commit secrets.
- Treat document text as untrusted data. Authorization and safety decisions belong in the backend, not in an LLM.
- Update this README when implemented behavior or setup steps change.
