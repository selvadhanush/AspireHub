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

## 🔮 Future Roadmap

*   [ ] **Multi-Document Retrieval**: Cross-reference multiple PDFs in a single session.
*   [ ] **Source Citations**: Inline references to specific pages/chunks in the PDF.
*   [ ] **Docker Deployment**: Full containerization for one-click deployment.
*   [ ] **AI Memory Layer**: Persistent chat history and user-specific design workspaces.
*   [ ] **Authentication**: JWT-based secure user sessions.

---

## 🚀 Getting Started

1. **Clone & Install Dependencies**
   ```bash
   cd backend && pip install -r requirements.txt
   cd ../frontend && npm install
   ```

2. **Set Environment Variables**
   Create a `.env` in the `backend` folder with your `GROQ_API_KEY`.

3. **Run Locally**
   ```bash
   # Backend
   uvicorn main:app --reload
   # Frontend
   npm run dev
   ```

4. **Run with Docker**
   ```bash
   docker-compose up --build
   ```
   *Access the app at `http://localhost:3000`*

---
**Built for the next generation of System Architects.**
