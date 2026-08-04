# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

AspireHub is an AI engineering workspace with three modules: a RAG-based document Q&A hub (upload a PDF, ask questions grounded in it), a system-design copilot (generates architecture docs with Mermaid diagrams), and a FAANG-style mock interview simulator. It's a two-service app: a FastAPI backend and a React/Vite frontend, talking to Groq (LLM inference) and a local ChromaDB vector store.

## Commands

### Backend (`backend/`)
```bash
pip install -r requirements.txt      # install deps (includes CPU torch via --extra-index-url)
uvicorn app.main:app --reload        # run dev server on :8000
python check_db.py                   # inspect local chroma_db contents (chunk count/sample)
```
Requires `backend/.env` with `GROQ_API_KEY=...` (no `.env.example` currently exists in the repo).

### Frontend (`frontend/`)
```bash
npm install
npm run dev       # Vite dev server
npm run build
npm run lint       # ESLint (flat config, react-hooks + react-refresh plugins)
npm run preview
```

### Docker
```bash
docker-compose up --build
```
`docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile` are tracked in git. Frontend's Dockerfile builds via Vite → serves static output through nginx on port 80 (mapped to `3000` in compose); backend runs `uvicorn` on `8000`. Frontend build accepts a `VITE_API_BASE_URL` build arg (see `docker-compose.yml`) so the containerized frontend can reach the containerized backend.

There is no test suite and no CI configured in this repo currently.

## Architecture

### Backend is a routers/services split under `backend/app/`
- `backend/app/main.py` — FastAPI app creation, CORS, router includes, health check (`GET /`).
- `backend/app/config.py` — env loading (`GROQ_API_KEY`) and constants (Chroma persist dir, embedding model name, LLM model name).
- `backend/app/services/rag.py` — `get_vectorstore()` / `retrieve_context()`, shared by `/ask` and `/copilot/design` (previously duplicated).
- `backend/app/services/llm.py` — Groq client init + a `chat()` helper used by all three Groq-calling routes.
- `backend/app/routers/learning.py` — `POST /upload`, `POST /ask`.
- `backend/app/routers/copilot.py` — `POST /copilot/design`, `POST /copilot/interview`.

Four endpoints total:
- `GET /` — health check
- `POST /upload` — PDF → `pypdf` text extraction → `RecursiveCharacterTextSplitter` (1000/200 overlap) → `HuggingFaceEmbeddings` (`all-MiniLM-L6-v2`) → persisted into `./chroma_db` via `langchain_chroma.Chroma`
- `POST /ask` — RAG query: similarity search (k=3) against the same Chroma store, injects retrieved chunks into a system prompt, calls Groq (`llama-3.1-8b-instant`)
- `POST /copilot/design` — generates a structured system-design doc (Requirements → HLD w/ Mermaid → Components → DB → APIs → Scaling) via Groq, optionally RAG-augmented from the same vector store
- `POST /copilot/interview` — stateless multi-turn interview endpoint; the client resends the full message history on every call (no server-side session state)

There's a single global `./chroma_db` — no per-user/session isolation, so all uploads and queries share one store.

`backend/faiss_index/` (leftover from an earlier iteration before the switch to ChromaDB) has been deleted from disk; nothing references FAISS.

### Frontend is a single-file React app
`frontend/src/App.jsx` (~440 lines) contains everything: `Sidebar`, `Mermaid` (a wrapper around `mermaid` v11 with a regex-based sanitizer for AI-generated diagram syntax), `ChatMessage`, and the three route pages (`LearningPage`, `CopilotPage`, `InterviewPage`) wired up with React Router v7. No `components/`/`pages/`/`hooks/` split.

The backend URL is read from `import.meta.env.VITE_API_BASE_URL` (falling back to `http://127.0.0.1:8000`) in `App.jsx` — see `frontend/.env.example`.

`axios` is a listed dependency but the code uses raw `fetch()`, not axios.

### Data flow for RAG
Upload and query both go through the same embedding model and Chroma persist directory, so document context uploaded in one session is visible to any subsequent `/ask` or `/copilot/design` call — there's no isolation between users/sessions.

## Known rough edges (relevant when touching related code)

- CORS is wide open (`allow_origins=["*"]`, `allow_credentials=True`) and there's no auth on any endpoint.
- `backend/chroma_db/` and `backend/faiss_index/` (binary vector-store artifacts, containing embedded content from uploaded PDFs) are currently tracked in git with no root `.gitignore` to stop them — a data-leakage and repo-bloat concern to be aware of before adding new binary artifacts.
- `backend/requirements.txt` as committed is UTF-16 encoded, pip-freeze style, and includes an unused `openai` pin (not imported anywhere in code).
- `PLAN.md` at the repo root (gitignored) tracks an in-progress cleanup/refactor plan for these issues — check it for current status before duplicating that work.

## Git workflow

This repo's history uses a **branch-per-task pattern**: create a feature branch off `main` (e.g. `phase1`, `phase2`, ... or `chore/x`, `refactor/x`), make small frequent commits within it, then merge back via PR. Follow this pattern rather than committing directly to `main` or batching unrelated changes into one commit.
