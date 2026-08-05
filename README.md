# AspireHub | AI Engineering Workspace 🧠🚀

**AspireHub** is a specialized engineering workspace designed for **System Design Architecture**, **RAG-based Learning**, and **FAANG-style Interview Simulation**. 

Unlike generic AI assistants, AspireHub provides a grounded, context-aware experience by combining Retrieval-Augmented Generation (RAG) with professional architectural tools.

---

## 💡 Why AspireHub?
Most AI learning tools generate generic, hallucinated responses without context awareness. AspireHub was built to solve this by providing:
*   **Grounded Generation**: Answers are strictly backed by your uploaded technical documentation.
*   **Architectural Precision**: Generates production-ready system designs with live Mermaid.js visualizations.
*   **Engineering Depth**: Moves beyond chat into structured workspaces for interview prep and system analysis.

---

## 🌟 Core Modules

### 1. RAG Learning Hub (Semantic Knowledge Base)
*   **Context-Aware Retrieval**: Upload technical PDFs and query them using semantic search.
*   **Vector Indexing**: Automatically chunks and indexes documents into a vector database for high-accuracy retrieval.
*   **Source Grounding**: AI responses are derived directly from the provided source material.

### 2. System Copilot (Architecture Engine)
*   **Mermaid-First Architecture**: Every design includes a live, professional Mermaid.js flowchart.
*   **Design Trade-off Analysis**: Generates structured cards covering DB schemas, API endpoints, and scaling strategies.
*   **Production-Ready**: Focuses on event-driven design, microservices, and fault tolerance.

### 3. Mock Interview Simulation
*   **FAANG-Style Training**: Interactive, back-and-forth system design interview practice.
*   **Real-time Feedback**: Get constructive critiques on your architectural choices and trade-offs.
*   **Dynamic Drills**: The AI interviewer identifies bottlenecks and drills deep into your proposed solutions.

---

## 🧠 System Architecture

```mermaid
graph TD
    User["User (Frontend)"] --> React["React + Vite UI"]
    React --> FastAPI["FastAPI Backend"]
    
    subgraph AI_Engine
        FastAPI --> Groq["Groq LLM (Llama 3.1 8B)"]
        FastAPI --> Chroma["ChromaDB Vector Store"]
    end
    
    subgraph RAG_Pipeline
        PDF["PDF Upload"] --> Extraction["PyPDF Extraction"]
        Extraction --> Chunking["LangChain Recursive Splitting"]
        Chunking --> Embeddings["HuggingFace Embeddings"]
        Embeddings --> Chroma
    end
    
    Chroma --> Search["Semantic Search / Retrieval"]
    Search --> Context["Context Injection"]
    Context --> Groq
    Groq --> Response["Grounded Engineering Response"]
```

---

## ⚙️ Technical Depth & Engineering Value

*   **RAG Pipeline Implementation**:
    1. **Extraction**: Uses `PyPDF` to parse complex document layouts.
    2. **Chunking**: Implements `RecursiveCharacterTextSplitter` for semantic coherence.
    3. **Vector Indexing**: Utilizes `all-MiniLM-L6-v2` embeddings stored in `ChromaDB`.
    4. **Retrieval**: Performs similarity search to fetch relevant context before LLM injection.
*   **LLM Orchestration**: Leverages **Groq** for sub-second inference latency, essential for interactive interview simulations.
*   **Event-Driven Visuals**: Real-time rendering of Mermaid.js diagrams from structured LLM outputs.

---

## 🛠️ Tech Stack

### Frontend
*   **React 19 + Vite**: High-performance rendering and state management.
*   **Lucide React**: Professional engineering iconography.
*   **React Markdown**: Renders complex technical documentation and code blocks.
*   **Mermaid.js**: Dynamic SVG architectural visualization.

### Backend
*   **FastAPI**: Asynchronous Python API framework.
*   **LangChain**: Core orchestration for RAG and text processing.
*   **ChromaDB**: High-performance local vector database.
*   **Groq SDK**: Blazing fast inference using Llama 3.1.

---

## ✅ Recently Shipped

*   [x] **Docker Deployment**: Full containerization (`docker-compose up --build`) — frontend (nginx) and backend (uvicorn) run as separate containers.
*   [x] **Env-based Configuration**: `backend/.env.example` and `frontend/.env.example` document required environment variables; the frontend's API base URL is now configurable via `VITE_API_BASE_URL` instead of hardcoded, so the Dockerized frontend can actually reach the Dockerized backend.
*   [x] **Git Hygiene**: Vector-store binary artifacts (`chroma_db/`, `faiss_index/`) removed from git tracking; root `.gitignore` added; dead `faiss_index` code path deleted.
*   [x] **Requirements Cleanup**: `backend/requirements.txt` pinned to exact known-working versions.
*   [x] **Backend Restructure**: `backend/main.py` split into `backend/app/` (`config`, `services/rag`, `services/llm`, `routers/learning`, `routers/copilot`, `main`); RAG/Groq logic previously duplicated across routes is now shared.
*   [x] **Minimal Test Coverage**: `pytest` route tests (`backend/tests/`) with the Groq client mocked, plus `ruff` linting (`backend/pyproject.toml`) for the backend.
*   [x] **Docs Pass**: README and `CLAUDE.md` brought in sync with the current repo state.
*   [x] **Backend Layered Architecture**: `backend/app/` now has `schemas/`, `repositories/vector_store.py` (all Chroma access behind one `VectorStoreRepository`, embedding model/Chroma handle built once instead of per-request), `dependencies.py` (`Depends`-based providers), `exceptions.py` (typed `AppError` hierarchy + global handler replacing per-route blanket `except Exception`), and `logging.py` (per-request structured logging). No external behavior change — same 4 endpoints, same responses.
*   [x] **API Integration Test Coverage**: `backend/tests/` split into `test_learning.py`/`test_copilot.py` with shared `conftest.py` fixtures (mocked `VectorStoreRepository`, hand-rolled in-memory PDF fixtures, Groq-key overrides) — 23 tests covering happy paths and error paths (bad uploads, missing `GROQ_API_KEY`, malformed requests, empty context) for all 4 endpoints.
*   [x] **Multi-Document Retrieval & Source Citations**: `/upload` now chunks per-page and tags each chunk with `document_id`/`filename`/`page_number` metadata; `/ask` and `/copilot/design` accept an optional `document_ids` list to scope retrieval and return a `sources` list of the documents/pages actually used. A document picker in the Learning Hub sidebar (shared with the Copilot page) lets you scope questions to selected uploads, and responses show a "Sources: file p.N" footer.
*   [x] **Accounts & Persistent Chat History**: JWT-based auth (`POST /auth/register`, `POST /auth/login`, `GET /auth/me`) backed by a SQLite persistence layer (`backend/app/db.py`, SQLAlchemy models for users/documents/chat sessions/messages). `/upload`, `/ask`, `/copilot/design`, `/copilot/interview` all now require a valid token; uploaded documents are owned per-user, and every exchange across all three modules is persisted to a `ChatSession`/`ChatMessage` history retrievable via `GET /sessions`, `GET /sessions/{id}`, `DELETE /sessions/{id}`. `/copilot/interview`'s request shape changed from client-resends-full-history to server-owns-history (`{session_id, message}`). Frontend: login/register pages, a `RequireAuth` route guard, and a per-module history sidebar to reopen past sessions.
*   [x] **Streaming Responses & Retrieval Caching**: `/ask`, `/copilot/design`, `/copilot/interview` now stream tokens as they arrive (Groq `stream=True`) instead of blocking for the full completion — the session id moves to an `X-Session-Id` response header, and `/ask`/`/copilot/design` append a `sources` JSON payload after a sentinel marker in the streamed body. The embedding model/vectorstore and Groq client are now built once at app startup (`app.state`, via a FastAPI `lifespan`) rather than as bare module globals, and a small in-memory LRU (`RetrievalCache`) skips redundant Chroma lookups for repeated identical `(prompt, document_ids)` queries. `backend/Dockerfile` is now a multi-stage build so the final image doesn't carry build tooling.

## 🔮 Planned Next

Foundation/hygiene work remaining (see `PLAN.md`):
*   [ ] **Frontend Smoke Tests**: no test runner is configured for `frontend/` yet. Recommended: `vitest` + `@testing-library/react` with 1-2 smoke tests (e.g. `Sidebar` renders, route navigation works).

Larger features (planned for after the foundation work above lands):
*   [ ] **Security Hardening**: Locked-down CORS, rate limiting, input validation on uploads, JWT expiry/refresh.

---

## 🚀 Getting Started

1. **Clone & Install Dependencies**
   ```bash
   cd backend && pip install -r requirements.txt
   cd ../frontend && npm install
   ```

2. **Set Environment Variables**
   ```bash
   cp backend/.env.example backend/.env       # fill in GROQ_API_KEY
   cp frontend/.env.example frontend/.env     # optional for local dev; defaults to http://127.0.0.1:8000
   ```

3. **Run Locally**
   ```bash
   # Backend
   uvicorn app.main:app --reload
   # Frontend
   npm run dev
   ```

4. **Run with Docker**
   ```bash
   docker-compose up --build
   ```
   *Access the app at `http://localhost:3000`*. The frontend container is built with `VITE_API_BASE_URL=http://localhost:8000` (browser-reachable) so it can call the backend container.

5. **Test & Lint**
   ```bash
   # Backend
   cd backend && pytest tests/ && ruff check app tests
   # Frontend
   cd frontend && npm run lint
   ```

---
**Built for the next generation of System Architects.**
