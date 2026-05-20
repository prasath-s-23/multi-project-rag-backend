# Multi-Project RAG — Backend

FastAPI backend for a lightweight, multi-project Retrieval-Augmented Generation system. Pairs with the React frontend in the companion repo.

## Stack

- **FastAPI** · Uvicorn · Pydantic
- **Qdrant** — single collection, metadata filtering for project isolation
- **Gemini** (`google-generativeai`) — chat + optional embeddings
- **BGE-small** (sentence-transformers) — default embeddings
- **PyMuPDF / Unstructured / python-docx** — document parsing

## Architecture

```
HTTP request
  ↓
api/ routes (admin, projects, session)
  ↓
services/ (chat_service, ingestion_service)
  ↓
sessions/  (RAM-only)   project_manager/ (filesystem JSON)
  ↓                     ↓
retriever/  ─→ embeddings/  ─→ vector_store/ (Qdrant)
                                ↓
                          parsers/ (chunking)
```

**Project isolation:** every Qdrant point carries `project_id` payload. Searches use a `MatchAny` filter built from `allowed_projects = [active, ...related]`. Unrelated projects can never leak into retrieval.

**Sessions:** RAM only. Server restart wipes them. Export/import gives users their own conversational memory file.

**Admin:** single-admin lock file (`data/admin.lock`) with 30s heartbeat and 30-minute stale eviction.

## Layout

```
backend/
├── main.py                FastAPI entrypoint
├── config.py              Env-driven settings
├── api/                   HTTP routes
│   ├── routes_admin.py
│   ├── routes_projects.py
│   ├── routes_session.py
│   └── deps.py
├── services/              Orchestration
│   ├── chat_service.py
│   └── ingestion_service.py
├── retriever/             Project-isolated retrieval
├── embeddings/            BGE or Gemini embedder
├── vector_store/          Qdrant client
├── parsers/               PDF / DOCX / TXT / CSV + chunker
├── sessions/              RAM session manager
├── admin/                 Lock file manager
├── project_manager/       Project CRUD + relations
├── llm/                   Gemini chat client
├── storage/               Python helpers for filesystem paths (NOT runtime data)
└── models/                Pydantic schemas
```

Runtime state lives in `./data/` (gitignored). The `storage/` directory is a Python package containing path helpers — do not put runtime files there.

## Setup

### 1. Qdrant

```bash
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant
```

### 2. Backend

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env       # set GEMINI_API_KEY, ADMIN_PASSWORD
uvicorn main:app --reload --port 8000
```

First run downloads BGE-small (~130MB). Switch to Gemini embeddings with `EMBEDDING_PROVIDER=gemini` in `.env`.

## Environment

See `.env.example`. Required: `GEMINI_API_KEY`, `ADMIN_PASSWORD`. Defaults: Qdrant at `http://localhost:6333`, single collection `main_collection`, storage at `./data`, session TTL 30 min, admin lock stale at 30 min.

## Endpoints

**User**
- `GET  /projects` — list projects (with chunk counts)
- `GET  /projects/{project_id}` — single project + relations
- `POST /session/create` — RAM session
- `POST /session/end`
- `POST /project/switch` `{session_id, project_id}`
- `POST /chat` `{session_id, message}`
- `GET  /session/export?session_id=...` — JSON download
- `POST /session/import?session_id=...` — multipart upload

**Admin** (`X-Admin-Session` header required)
- `POST   /admin/login` · `POST /admin/heartbeat` · `POST /admin/logout` · `GET /admin/status`
- `POST   /project/create`
- `POST   /project/upload` — multipart `project_id` + `file`
- `POST   /project/relation/add` · `POST /project/relation/remove`
- `DELETE /project/delete/{project_id}`

## Architecture rules

- No PostgreSQL, no Redis.
- Chat history exists only in process RAM.
- Single Qdrant collection; isolation via payload filter.
- One admin at a time, lock file + heartbeat.
- Retrieval scope strictly limited to active project + entries in `relations.json`.
- Session export includes only conversational memory (no embeddings, no chunks).
- Import validates referenced projects against current filesystem state.

## Future upgrade hooks

- **Reranker** — drop a cross-encoder step into `retriever/` between Qdrant search and LLM call.
- **Hybrid search** — add a sparse store and fuse with the dense results.
- **Streaming** — add `/chat/stream` route yielding Gemini chunks over WebSocket.
- **Async ingestion** — push `ingest_file` to a background queue.
- **SQLite migration** — swap `project_manager/` internals; API unchanged.
