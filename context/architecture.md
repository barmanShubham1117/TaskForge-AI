# Architecture Context

## Stack

| Layer        | Technology                         | Role |
|-------------|-----------------------------------|------|
| Backend     | FastAPI                           | API layer for orchestration |
| UI          | Streamlit                         | User interface |
| LLM         | OpenAI + fallback (Groq/local)    | Task extraction + planning |
| Embeddings  | BGE (sentence-transformers)       | Semantic retrieval |
| Vector DB   | Chroma                            | Stores team + doc embeddings |
| RAG         | LlamaIndex                        | Retrieval orchestration |
| Agents      | Custom (Planner + Assigner)       | Task + assignment logic |
| Export      | JSON / CSV                        | Output delivery |

---

## System Boundaries

- `app/` → FastAPI entrypoint and routing
- `services/` → LLM + embedding logic
- `rag/` → ingestion + retrieval pipeline
- `agents/` → Planner + Assigner agents
- `data/` → team + company documents
- `ui/` → Streamlit frontend

---

## Core Flow

1. User submits transcript
2. Planner Agent:
   - Extracts tasks
   - Generates sprint structure
3. RAG retrieves:
   - Team capabilities
   - Company rules
4. Assigner Agent:
   - Assigns tasks using retrieved context
5. Output returned as strict JSON
6. Export service converts to CSV (optional)

---

## Storage Model

- **Vector DB (Chroma)**:
  - Team profiles
  - Company guidelines

- **Local File Storage**:
  - Input transcripts
  - Output JSON/CSV

---

## Auth Model

- No authentication (MVP)
- Single-user system

---

## Invariants

1. All LLM outputs must be structured JSON
2. RAG is used ONLY for context retrieval (not generation)
3. Agents must be independent (Planner ≠ Assigner)
4. No business logic inside UI layer
5. API layer orchestrates all flows
6. No direct LLM calls from UI