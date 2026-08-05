# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

AspireHub is an AI engineering workspace with three modules: a RAG-based document Q&A hub (upload a PDF, ask questions grounded in it), a system-design copilot (generates architecture docs with Mermaid diagrams), and a FAANG-style mock interview simulator. It's a two-service app: a FastAPI backend and a React/Vite frontend, talking to Groq (LLM inference), a local ChromaDB vector store, and a local SQLite database (accounts, document ownership, chat history).

## Commands

### Backend (`backend/`)
```bash
pip install -r requirements.txt      # install deps (includes CPU torch via --extra-index-url)
uvicorn app.main:app --reload        # run dev server on :8000
python check_db.py                   # inspect local chroma_db contents (chunk count/sample)
pytest tests/                        # run the backend test suite (Groq/Chroma mocked, SQLite in-memory)
ruff check app tests                 # lint
```
Requires `backend/.env` with `GROQ_API_KEY=...` (see `backend/.env.example`). `JWT_SECRET_KEY` has an insecure dev-only default in `config.py` if unset — fine for local dev, must be overridden for anything shared.

### Frontend (`frontend/`)
```bash
npm install
npm run dev       # Vite dev server
npm run build
npm run lint       # ESLint (flat config, react-hooks + react-refresh plugins)
npm run preview
```
No frontend test runner is configured yet (see README's "Planned Next").

### Docker
```bash
docker-compose up --build
```
`docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile` are tracked in git. Frontend's Dockerfile builds via Vite → serves static output through nginx on port 80 (mapped to `3000` in compose); backend runs `uvicorn` on `8000`. Frontend build accepts a `VITE_API_BASE_URL` build arg (see `docker-compose.yml`) so the containerized frontend can reach the containerized backend.

## Architecture

### Backend is a layered monolith under `backend/app/`
- `backend/app/main.py` — FastAPI app creation (with a `lifespan` that calls `init_db()` on startup), CORS, router includes, health check (`GET /`).
- `backend/app/config.py` — env loading (`GROQ_API_KEY`, `JWT_SECRET_KEY`/`JWT_ALGORITHM`) and constants (Chroma persist dir, embedding model name, LLM model name).
- `backend/app/db.py` — SQLAlchemy engine/session/`Base` for the local SQLite DB (`aspirehub.db`, gitignored). No Alembic — `Base.metadata.create_all` on startup.
- `backend/app/models/` — SQLAlchemy ORM: `User`, `Document` (links a Chroma `document_id` to its owner), `ChatSession`, `ChatMessage`.
- `backend/app/schemas/` — Pydantic request/response models, split by feature (`learning.py`, `copilot.py`, `auth.py`, `chat.py`).
- `backend/app/repositories/` — `vector_store.py` (`VectorStoreRepository`, all Chroma access, built once via `dependencies.get_vector_store_repo`), `user_repo.py`, `document_repo.py` (`get_owned` is the per-user document isolation check).
- `backend/app/services/` — `llm.py` (Groq client + `chat()`), `auth.py` (password hashing via passlib, JWT issue/verify via PyJWT), `chat_history.py` (session/message persistence, `get_session_owned` is the per-user isolation check).
- `backend/app/dependencies.py` — `Depends`-based providers: `get_settings`, `get_vector_store_repo`, `require_groq_api_key`, `get_db`, `get_current_user` (JWT via `HTTPBearer`, not OAuth2PasswordBearer — login is JSON, not form-encoded).
- `backend/app/exceptions.py` — typed `AppError` hierarchy (`LLMConfigError`, `LLMCallError`, `DocumentProcessingError`, `AuthError`/`InvalidCredentialsError`/`TokenExpiredError`/`InvalidTokenError`, `UserAlreadyExistsError`, `NotFoundError`) + a global exception handler.
- `backend/app/logging.py` — per-request structured logging middleware.
- `backend/app/routers/` — `learning.py` (`/upload`, `/ask`, `/documents`), `copilot.py` (`/copilot/design`, `/copilot/interview`), `auth.py` (`/auth/register`, `/auth/login`, `/auth/me`), `sessions.py` (`/sessions`, `/sessions/{id}`).

All routes below `GET /` require a valid JWT (`Depends(get_current_user)`):
- `GET /` — health check (unauthenticated)
- `POST /auth/register` / `POST /auth/login` — issue a JWT; `GET /auth/me` — current user
- `POST /upload` — PDF → per-page `pypdf` text extraction → `RecursiveCharacterTextSplitter` (1000/200 overlap) chunked per page (each chunk tagged with `document_id`/`filename`/`page_number` Chroma metadata) → `HuggingFaceEmbeddings` (`all-MiniLM-L6-v2`) → persisted into `./chroma_db`; also records ownership in the SQL `documents` table
- `GET /documents` — the caller's own uploaded documents (SQL-backed, not a Chroma scan)
- `POST /ask` — RAG query, optionally scoped to specific `document_ids` (ownership-checked via `document_repo.get_owned`, and cached via `RetrievalCache` for repeated identical queries). **Streams** the answer as plain text (`StreamingResponse`, Groq `stream=True` via `services/llm.chat_stream`); the session id comes back as an `X-Session-Id` header (set before the body streams), and a trailing `"\n\n<<<SOURCES>>>" + json` sentinel carries the sources list after the answer text. Persistence happens after the stream completes, via `chat_history.append_exchange` on its own DB session (not the request-scoped one, which is already closed by the time a `StreamingResponse` body generator runs — see that function's docstring). A mid-stream Groq failure can't become an HTTP 500 once headers are sent, so it surfaces as an in-band `"\n\n<<<ERROR>>>"` marker instead.
- `POST /copilot/design` — same shape as `/ask` (RAG-augmented, multi-doc-scoped, cached, streamed, sources sentinel) but generates a structured system-design doc (Requirements → HLD w/ Mermaid → Components → DB → APIs → Scaling)
- `POST /copilot/interview` — multi-turn interview endpoint; the server owns history now (`{session_id, message}` request, not a client-resent transcript) via `ChatSession`/`ChatMessage`; also streamed, no sources sentinel
- `GET /sessions?module=` / `GET /sessions/{id}` / `DELETE /sessions/{id}` — a user's own chat history, per module (`"learning" | "copilot_design" | "interview"`)

`backend/faiss_index/` (leftover from an earlier iteration before the switch to ChromaDB) has been deleted from disk; nothing references FAISS.

### Frontend
`frontend/src/App.jsx` still holds most of the UI (`Sidebar`, `Mermaid`, `ChatMessage`, `HistorySidebar`, and the three module pages) — the full `components/`/`pages/`/`hooks/` split is deferred to a later cleanup pass. `context/AuthContext.jsx` and `context/DocumentsContext.jsx` are separate files, as are `api/client.js` (an `apiFetch` wrapper adding the JWT header and clearing the session on a 401), `hooks/useStreamingFetch.js` (`streamChatResponse` — consumes the streaming routes above, splitting off the sources/error sentinel), `components/RequireAuth.jsx`, and `pages/LoginPage.jsx`/`RegisterPage.jsx`.

The backend URL is read from `import.meta.env.VITE_API_BASE_URL` (falling back to `http://127.0.0.1:8000`) — see `frontend/.env.example`. The JWT is stored in `localStorage` under `aspirehub_token`.

`axios` is a listed dependency but the code uses raw `fetch()` (via `apiFetch`), not axios.

### Data flow for RAG + isolation
Chroma itself has no per-user concept — `document_ids` passed into `/ask`/`/copilot/design` are validated against the SQL `documents` table (`document_repo.get_owned`) before they ever reach a Chroma `where` filter, which is the actual isolation boundary. Chat history isolation works the same way via `chat_history.get_session_owned`.

## Known rough edges (relevant when touching related code)

- CORS is still wide open (`allow_origins=["*"]`, `allow_credentials=True`) even though routes now require auth — tightening this is planned (`security/isolation-and-hardening`).
- `JWT_SECRET_KEY` has an insecure hardcoded dev fallback in `config.py`; no token expiry/refresh handling yet.
- No rate limiting, no max upload size, no `document_ids` format validation.
- `PLAN.md` at the repo root (gitignored) tracks the in-progress improvement plan and its status — check it before duplicating work.

## Git workflow

This repo's history uses a **branch-per-task pattern**: create a feature branch off `main` (e.g. `phase1`, `phase2`, ... or `chore/x`, `refactor/x`, `feature/x`), make small frequent commits within it, then merge back via PR. Follow this pattern rather than committing directly to `main` or batching unrelated changes into one commit.
