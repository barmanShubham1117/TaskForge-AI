# Code Standards

## General

- Keep modules single-purpose and aligned with the current architecture.
- Do NOT mix:
  - LLM logic
  - Retrieval logic
  - API orchestration
  - UI rendering
- Fix the root cause (prompt, retrieval, validation, or service behavior) instead of post-processing outputs.

---

## Python Standards

- Use type hints everywhere.
- Validate all external input at the boundary (API request, UI form, file upload, or integration payload).
- Prefer small, composable helpers over large procedural functions.
- Use the shared logger from `utils/logger.py` for application-level logging.
- Avoid mutating global state unless the module intentionally encapsulates it (for example, cached embedding models).

---

## FastAPI

- One responsibility per route.
- Validate request schemas before processing.
- Return a consistent response envelope for API endpoints:
  - `success`
  - `data`
  - `error`
- Use `HTTPException` for expected failures and preserve meaningful error messages.
- Use `RequestValidationError` handling for invalid payloads.
- Keep orchestration in `app/main.py`; do not move business logic into the UI.

---

## UI

- `ui/` must only render data and call backend endpoints.
- The Streamlit app must not call LLMs directly.
- The UI should surface loading states, API errors, and export results clearly.
- Use the backend as the source of truth for planning, employee CRUD, and Trello export.

---

## LLM Usage

- Prompts must be deterministic and validated against a schema.
- LLM outputs must be structured JSON and be parseable without manual cleanup.
- Prefer one well-defined prompt per task instead of ad hoc prompt construction.
- Do not call LLM services directly from UI or route handlers other than through the agent/services layer.

---

## Agents

- `PlannerAgent` is responsible only for transcript analysis and sprint plan generation.
- `AssignerAgent` is responsible only for task assignment using retrieval results and the assignment prompt.
- Agents must not directly manage persistence, UI concerns, or export logic.
- Assignment decisions must be validated against the candidate pool before being merged into the plan.

---

## RAG

- Retrieval logic must be isolated in `rag/` and `tools/`.
- `EmbeddingService` is the only component responsible for embedding generation.
- `DBService` is the only component responsible for ChromaDB access.
- Use retrieval output for candidate selection and context, not as a replacement for schema validation or business rules.
- Retrieval helpers should be reusable and testable.

---

## Data

- Employee data should be validated before ingestion and persisted in ChromaDB.
- Embeddings must be generated from normalized employee/document text.
- Runtime outputs should be JSON and, where applicable, Trello cards.
- Sample team data belongs in `data/` and should be treated as seed data, not production state.
- Persistent storage belongs in `chroma_data/` and log files belong in `logs/`.

---

## Integrations

- Trello export logic belongs in `integrations/` and is called by the API layer.
- Trello requests must validate required credentials and target list IDs before export.
- Ignore non-Trello label values when building `idLabels` payloads.
- Export failures must be surfaced clearly, not silently swallowed.

---

## File Organization

- `app/` → API layer, request models, config, and route orchestration
- `ui/` → Streamlit frontend and API client only
- `agents/` → decision-making and planning/assignment behavior
- `services/` → LLM, embedding, and database services
- `rag/` → ingestion and retrieval pipelines
- `tools/` → reusable retrieval helpers for agents
- `integrations/` → external service adapters such as Trello
- `models/` → validation and serialization models
- `data/` → seed or sample data
- `logs/` → runtime logs
- `chroma_data/` → persistent vector database storage