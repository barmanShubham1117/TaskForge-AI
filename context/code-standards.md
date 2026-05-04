# Code Standards

## General

- Keep modules single-purpose
- Do NOT mix:
  - LLM logic
  - Retrieval logic
  - API logic
- Fix root cause (prompt, retrieval), not output formatting

---

## Python Standards

- Use type hints everywhere
- Validate all external inputs
- Avoid global state

---

## FastAPI

- One responsibility per route
- Validate request schema before processing
- Return consistent JSON responses

---

## LLM Usage

- Prompts must:
  - Be deterministic
  - Enforce JSON output
- No free-form outputs allowed

---

## Agents

- Planner Agent:
  - ONLY creates tasks + sprint structure
- Assigner Agent:
  - ONLY assigns tasks using RAG

Do not mix responsibilities

---

## RAG

- Retrieval must be:
  - Isolated
  - Reusable
- No direct embedding logic inside agents

---

## Data

- Team data → JSON
- Embeddings → Vector DB
- Outputs → JSON + CSV

---

## File Organization

- `services/` → LLM + embeddings
- `rag/` → retrieval logic
- `agents/` → decision-making
- `app/` → API layer
- `ui/` → frontend only