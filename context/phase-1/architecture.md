# Architecture Context

## Current Stack

| Layer | Technology | Role |
|---|---|---|
| Backend | FastAPI | API layer for orchestration, validation, employee CRUD, sprint planning, and Trello export |
| UI | Streamlit | Frontend for transcript input, plan rendering, employee management, and export controls |
| API Client | `requests` | Streamlit client that calls the FastAPI backend |
| LLM | Groq primary, Ollama fallback | Task planning and assignment prompts |
| Embeddings | `sentence-transformers` with `BAAI/bge-small-en` | Vector generation for employee and document text |
| Vector DB | ChromaDB (persistent) | Stores employee embeddings and metadata in `chroma_data/` |
| RAG | Custom retrieval pipeline | Semantic employee and document search |
| Agents | Custom `PlannerAgent` and `AssignerAgent` | Planning and assignment logic |
| Export | Trello API | Creates Trello cards from generated sprint tasks |

---

## Current System Boundaries

- `app/` → FastAPI app, request models, configuration, and route orchestration
- `ui/` → Streamlit UI and API client only
- `agents/` → Planner and Assigner agents
- `services/` → LLM, embedding, and database services
- `rag/` → ingestion and retrieval pipelines
- `tools/` → retrieval helper layer used by agents
- `integrations/` → Trello service
- `models/` → sprint and employee validation models
- `data/` → sample employee data for ingestion
- `logs/` → runtime logs
- `chroma_data/` → persistent ChromaDB storage

---

## Current Runtime Flow

1. The FastAPI app starts and warms the embedding model during startup.
2. The UI calls `POST /api/plan-sprint` with a transcript.
3. The backend checks that employee data exists in ChromaDB.
4. `PlannerAgent` generates a sprint plan from the transcript.
5. `AssignerAgent` retrieves candidate employees and assigns tasks using the LLM prompt + retrieval output.
6. The API returns a wrapped response containing the assigned plan and elapsed time.
7. The UI renders the sprint plan and supports JSON download.
8. The UI or external clients can call `POST /api/export-trello` to create Trello cards for tasks.

---

## Current Storage Model

- **ChromaDB**:
  - `employees` collection for employee profiles and embeddings
  - `documents` collection for ingestable documents and company content
  - Persisted under `chroma_data/`

- **Local files**:
  - `data/team.json` contains sample employee data
  - `logs/` stores daily backend log files
  - `.env` is read by `app/config.py` for optional Trello credentials

---

## Current External Integrations

- **Groq / Ollama**: LLM provider selection for planning and assignment
- **Trello**: Optional export integration for sprint tasks

---

## Current Auth / Access Model

- No authentication or multi-user access control
- Single-user MVP
- Trello credentials are optional at runtime and may be provided in `.env` or request payloads

---

## Current Invariants

1. All LLM outputs must be structured JSON and are validated before use
2. RAG is used for retrieval and candidate selection; it is not the sole generator of the final plan
3. `PlannerAgent` and `AssignerAgent` remain independent responsibilities
4. UI code does not contain business logic beyond rendering and API requests
5. The API layer orchestrates planning, employee CRUD, and export flows
6. No direct LLM calls are made from the UI layer
7. Employee metadata and embeddings are persisted in ChromaDB for reuse across planning and assignment
8. Trello export is intentionally optional and requires valid Trello credentials