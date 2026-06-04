# TaskForge AI

TaskForge AI is an AI delivery planning copilot that turns raw project discussions into persistent, evaluated sprint planning workspaces.

Phase 2 is complete. The product has evolved from a transcript-to-sprint generator into a React-based planning command center with clarification, streaming progress, employee-aware assignment, deterministic evaluation, warnings, controlled repair actions, and Trello export.

## Screenshots

![TaskForge AI workspace command center](docs/assets/phase-2-workspace-command-center.png)

![TaskForge AI employee management modal](docs/assets/phase-2-employee-management.png)

Screenshot assets:

- `docs/assets/phase-2-workspace-command-center.png`
- `docs/assets/phase-2-employee-management.png`

## What It Does

- Converts meeting transcripts and requirements into structured multi-sprint plans.
- Detects missing planning context and asks optional clarification questions.
- Retrieves employee profiles from local ChromaDB storage for assignment context.
- Assigns tasks with deterministic scoring, profile matching, and concise reasoning summaries.
- Scores generated plans for context relevance, assignment confidence, retrieval precision, sprint balance, and workload distribution.
- Shows warnings for planning risks such as sprint overload, missing dependencies, low-confidence assignment, and missing QA ownership.
- Provides user-applied repair actions for localized, deterministic plan corrections.
- Persists planning workspaces in SQLite and lets the frontend hydrate saved workspaces.
- Exports validated workspaces to Trello using request-scoped credentials and streamed export progress.

## Architecture

TaskForge AI uses a split frontend/backend architecture.

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React, Vite, TypeScript, TailwindCSS, Radix/shadcn-style primitives | Interactive planning workspace |
| Backend | FastAPI | API routes, orchestration, SSE streaming |
| LLM | Groq primary, Ollama fallback | Planning, interpretation, reasoning summaries |
| Embeddings | sentence-transformers, `BAAI/bge-small-en` | Employee profile embeddings |
| Vector Store | ChromaDB | Local employee retrieval |
| Workspace Store | SQLite | Persisted planning workspaces |
| Export | Trello adapter behind provider-neutral export pipeline | Board, list, and card creation |

Core directories:

- `app/` - FastAPI app, API routes, orchestration, streaming helpers.
- `agents/` - Planner, assigner, and clarification workflows.
- `services/` - LLM, workspace, employee, evaluation, validation, and repair services.
- `rag/` - retrieval, ingestion, and ranking pipeline.
- `repositories/` - employee and export repository adapters.
- `integrations/` - Trello client integration.
- `models/` - Pydantic and dataclass contracts.
- `ui/react-app/` - Phase 2 React planning workspace.
- `context/phase-2/` - product, architecture, UI, standards, feature specs, and progress docs.
- `tests/` - backend unit and orchestration coverage.

## Phase 2 Workflow

1. User pastes a transcript in the React workspace.
2. Clarification preflight checks for missing scope, priorities, timeline, or stack.
3. The backend streams planning progress through SSE.
4. Planner creates sprint structure and task metadata.
5. Retrieval finds employee candidates from local ChromaDB.
6. Assigner selects owners and emits safe reasoning summaries.
7. Evaluation and validation produce scores and warnings.
8. Workspace state is persisted in SQLite.
9. The frontend renders sprint boards, metrics, warnings, repair actions, and saved workspace hydration.
10. User can apply deterministic repairs or export the final workspace to Trello.

## Key Features

### AI Planning Workspace

- Dark command-center UI.
- Saved workspace sidebar.
- Transcript input with streaming workflow status.
- Sprint board rendering from persisted backend state.
- Structured reasoning and progress visualization.
- Accessible tooltips on key controls and evaluation metrics.

### Clarification Engine

- Detects missing planning context before sprint generation.
- Asks up to three optional questions.
- Appends user answers to the planning context without creating a chat workflow.

### Evaluation and Warnings

- Deterministic scoring for:
  - context relevance,
  - assignment confidence,
  - retrieval precision,
  - sprint balance,
  - workload distribution.
- Validation warnings for delivery risks.
- Right-sidebar confidence and warning panels.

### Self-Healing Planning

- Lists repair candidates from warnings and evaluation thresholds.
- Applies one user-approved repair at a time.
- Keeps repair behavior backend-owned, deterministic, localized, and persisted.

### Employee Management

- Manage employee profiles in the React modal.
- Auto-generated IDs such as `emp-001`.
- Availability constrained to `High`, `Medium`, or `Low`.
- Skill and role metadata stays synchronized with retrieval.
- Voice-assisted extraction can fill employee profile fields and professional background.

### Trello Export

- Validates workspace readiness before export.
- Uses runtime Trello credentials only; credentials are not persisted.
- Maps sprints to Trello lists and tasks to cards.
- Streams export progress to the frontend.
- Stores export history metadata without secrets.
- Uses a provider-neutral repository boundary so future project-management adapters can be added cleanly.

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 20+
- npm
- Git
- Optional: Groq API key
- Optional: Ollama running locally for fallback generation
- Optional: Trello API key/token for export

### Backend Setup

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

Create a `.env` file when you need LLM or Trello integrations:

```text
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
GROQ_TIMEOUT=30

OLLAMA_ENDPOINT=http://localhost:11434/api/generate
OLLAMA_MODEL=gemma4:latest
OLLAMA_TIMEOUT=60

TRELLO_API_BASE_URL=https://api.trello.com/1
```

Trello API key and token are entered in the frontend export modal for each request.

Start the backend:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

In a second terminal:

```powershell
cd ui/react-app
npm install
npm run dev
```

Open:

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/api/health`

## API Overview

Primary Phase 2 endpoints:

- `GET /api/health`
- `POST /api/clarification`
- `POST /api/generate-plan`
- `POST /api/generate-plan/stream`
- `GET /api/workspaces`
- `GET /api/workspace/{workspace_id}`
- `GET /api/workspace/{workspace_id}/repairs`
- `POST /api/workspace/{workspace_id}/repair`
- `POST /api/workspace/{workspace_id}/export/trello/validate`
- `POST /api/workspace/{workspace_id}/export/trello`
- `POST /api/workspace/{workspace_id}/export/trello/stream`
- `GET /api/workspace/{workspace_id}/exports`
- `GET /api/employees`
- `POST /api/employees`
- `POST /api/employees/extract`
- `GET /api/employees/{employee_id}`
- `PUT /api/employees/{employee_id}`
- `DELETE /api/employees/{employee_id}`

Legacy compatibility endpoints still exist for earlier employee ingestion and Trello export paths, but the React workspace uses the Phase 2 endpoints above.

## Data and Storage

- `chroma_data/` stores local ChromaDB collections for employee retrieval.
- SQLite workspace persistence is managed by `services/workspace/sqlite_repository.py`.
- `workspace_data/` is ignored for local workspace artifacts.
- `logs/` stores backend logs.
- Trello credentials are request-scoped and must not be stored in persistence, logs, or frontend storage.

## Testing and Verification

Backend tests:

```powershell
python -m pytest
```

Frontend production build:

```powershell
cd ui/react-app
npm run build
```

Current note: frontend build passes with an existing generated CSS optimizer warning from the UI toolchain. Some historical full-suite backend runs documented in `context/phase-2/progress-tracker.md` note unrelated validation expectation failures, while focused Phase 2 workflow suites have been verified throughout implementation.

## Project Status

Phase 2 is complete.

Completed capabilities include:

- persistent AI planning workspace,
- SSE planning progress,
- clarification preflight,
- employee retrieval and management,
- deterministic assignment selection,
- evaluation metrics,
- warning generation,
- self-healing repair actions,
- saved workspace hydration,
- Trello export workflow,
- tooltip-polished frontend controls.

See `context/phase-2/progress-tracker.md` for the detailed implementation history.
