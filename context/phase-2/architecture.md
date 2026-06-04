# TaskForge AI — Phase 2 Architecture Context

# Architecture Philosophy

Phase 2 evolves TaskForge AI from:
- a request-response planning API

into:
- a persistent interactive AI planning workspace.

The architecture prioritizes:
- controlled orchestration,
- deterministic validation,
- explainable AI workflows,
- lightweight infrastructure,
- and maintainable modularity.

The system intentionally avoids:
- autonomous multi-agent systems,
- recursive self-reflection loops,
- and enterprise-scale orchestration complexity.

---

# Core Architectural Principles

## 1. Pipeline-Driven Orchestration

The system uses centralized orchestration pipelines.

The orchestrator coordinates:
- generation,
- evaluation,
- validation,
- repair,
- editing,
- and export workflows.

---

## 2. Controlled Intelligence

AI is used for:
- transcript interpretation,
- sprint generation,
- conversational editing,
- and reasoning summaries.

Deterministic code handles:
- validation,
- scoring,
- balancing,
- warnings,
- and repair rules.

---

## 3. State-Based Planning

Phase 2 introduces persistent workspace state.

The planning session becomes a mutable state object instead of a one-time response payload.

---

## 4. Independent System Layers

Each subsystem must remain independently callable.

Core operations:
- generate
- evaluate
- validate
- repair
- edit
- export

should not be tightly coupled.

---

# Current Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React + Vite + Tailwind | Interactive AI planning workspace |
| Backend | FastAPI | API orchestration and streaming |
| LLM | Groq primary, Ollama fallback | Planning and conversational workflows |
| Embeddings | sentence-transformers (`BAAI/bge-small-en`) | Employee embeddings |
| Vector Store | ChromaDB | Local vector persistence |
| Streaming | SSE or WebSockets | Real-time reasoning updates |
| Speech | Web Speech API | Voice-assisted editing |
| Deployment | Docker | Local and cloud deployment |
| Frontend Hosting | Vercel | Free frontend deployment |
| Backend Hosting | Render / Railway | Free backend hosting |

---

# System Boundaries

# Frontend Responsibilities

The React frontend handles:
- transcript input,
- sprint rendering,
- conversational editing,
- reasoning visualization,
- evaluation dashboards,
- warning displays,
- export controls,
- and voice interaction.

The frontend contains:
- presentation logic,
- workspace interaction,
- and API communication only.

No business logic or AI orchestration should exist in the frontend.

---

# Backend Responsibilities

The FastAPI backend handles:
- orchestration,
- planning pipelines,
- assignment workflows,
- evaluation,
- repair operations,
- validation,
- export generation,
- and workspace state updates.

---

# Recommended Backend Structure

```txt
app/
  api/
  orchestration/
  validators/
  evaluation/
  operations/
  reasoning/
  streaming/
  config.py
  main.py

ui/
  react-app/

agents/
  planner/
  assigner/
  clarification/

services/
  llm/
  embeddings/
  trello/
  workspace/
  evaluation/
  repair/

rag/
  retrieval/
  ingestion/
  ranking/

tools/
  assignment_tools/
  validation_tools/

integrations/
  trello/

models/
  api/
  workspace/
  evaluation/
  operations/
  sprint/

data/
logs/
chroma_data/
```

---

# Recommended Frontend Structure

```txt
/ui
  /react-app
    /components
    /layouts
    /panels
    /workspace
    /reasoning
    /evaluation
    /warnings
    /operations
    /voice
    /services
    /hooks
    /types
```

---

# Core Runtime Flow

# Planning Flow

1. User submits transcript
2. Clarification engine analyzes missing context
3. Clarification questions are generated if needed
4. Planner generates sprint structure
5. Retrieval pipeline fetches employee candidates
6. Assigner allocates employees
7. Evaluation layer scores the plan
8. Validation layer detects risks
9. Repair rules execute if thresholds fail
10. Workspace state is returned
11. Frontend streams reasoning updates

---

# Editing Flow

1. User submits conversational edit request
2. Intent parser converts request into operations
3. Operation engine mutates workspace state
4. Evaluation layer re-runs impacted checks
5. Warning engine refreshes
6. Selective regeneration occurs if needed
7. Updated workspace state is returned

---

# Export Flow

1. User triggers export
2. Export pipeline loads the persisted WorkspaceState
3. Export validation checks workspace readiness before external calls
4. Export mapper converts workspace state into a provider-neutral board/list/card plan
5. Export pipeline resolves the target provider through the export repository registry
6. Provider repository creates external resources
7. Export history is appended to workspace metadata without credentials
8. Export status streams to frontend

The export pipeline depends on a provider-neutral repository interface instead
of directly importing Trello-specific clients. Trello is implemented as one
export repository adapter. Future providers such as Jira, GitHub Projects, or
Linear should be added by registering a new repository adapter while preserving
workspace validation, mapping, orchestration, SSE envelope, and frontend
workflow state.

The Trello repository creates:
   - boards
   - sprint lists
   - task cards

---

# Workspace State Model

Phase 2 introduces a persistent planning workspace state.

Recommended structure:

```json
{
  "plan": {},
  "evaluation": {},
  "warnings": [],
  "reasoning": [],
  "operations_history": [],
  "metadata": {},
  "repair_actions": []
}
```

The workspace state becomes the central system object.

---

# AI System Design

# Planner Layer

Responsible for:
- sprint generation,
- dependency sequencing,
- task breakdown,
- and sprint objectives.

---

# Assigner Layer

Responsible for:
- employee retrieval,
- assignment reasoning,
- workload analysis,
- and candidate ranking.

---

# Evaluation Layer

Responsible for:
- confidence scoring,
- retrieval quality,
- assignment relevance,
- workload balance,
- and sprint quality checks.

Evaluation remains lightweight and deterministic.

---

# Validation Layer

Responsible for:
- dependency checks,
- overload detection,
- missing ownership,
- timeline risks,
- and planning inconsistencies.

---

# Repair Layer

Responsible for:
- reranking,
- selective regeneration,
- rebalance operations,
- and localized corrections.

Repair workflows are:
- threshold-triggered,
- deterministic,
- and isolated.

---

# Reasoning Layer

Responsible for:
- streaming workflow updates,
- assignment explanations,
- retrieval summaries,
- and evaluation visibility.

The reasoning layer intentionally avoids exposing raw chain-of-thought outputs.

---

# Retrieval Architecture

# Vector Storage

ChromaDB persists:
- employee embeddings,
- employee metadata,
- and optional document embeddings.

Persistence directory:

```txt
/chroma_data
```

Employee profiles are managed through a backend-owned employee service and
repository layer over the existing Chroma `employees` collection. Managed
employee metadata includes:

```json
{
  "id": "emp-001",
  "name": "string",
  "designation": "string",
  "experience_years": 0,
  "availability": "High | Medium | Low",
  "skills": ["string"],
  "additional_info": "string"
}
```

Form-only create/update operations mutate only the main profile fields:
`name`, `designation`, `experience_years`, `availability`, and `skills`.
`id` is backend-generated and immutable. `additional_info` is preserved during
ordinary form updates and is only created or replaced by voice-assisted
employee extraction.

Voice-assisted employee extraction sends optional existing employee context to
the LLM. The extraction result first resolves the main employee fields and then
returns `additional_info` as a concise professional background sentence. The
validated backend response remains the source of truth for any mutation.

---

# Retrieval Pipeline

The retrieval layer performs:
- semantic employee matching,
- skill overlap retrieval,
- metadata filtering,
- and candidate ranking.

The system intentionally avoids:
- graph retrieval,
- hybrid search,
- reranking pipelines,
- and memory graphs.

---

# Evaluation Architecture

# Core Metrics

## Context Relevance

Measures relevance of retrieved employee profiles.

---

## Assignment Confidence

Measures assignment quality using:
- skill overlap,
- retrieval strength,
- workload balance,
- and historical fit.

---

## Retrieval Precision

Measures useful retrieved chunks vs total retrieved chunks.

---

## Sprint Balance

Measures workload distribution across sprints.

---

## Workload Distribution

Measures employee allocation fairness.

---

# Warning System Architecture

Warnings are generated through deterministic rules.

Examples:
- sprint overload
- dependency gaps
- low-confidence assignments
- missing ownership
- workload imbalance

Warnings are continuously recalculated after edits or repair operations.

---

# Conversational Editing Architecture

# Operation-Based Editing

The system does not allow unrestricted plan rewriting.

User instructions are converted into structured operations.

Examples:
- MOVE_TASK
- CHANGE_ASSIGNEE
- SPLIT_TASK
- CHANGE_PRIORITY
- REGENERATE_SPRINT

---

# Intent Parsing

The conversational layer converts:
- typed commands,
- voice commands,
- and natural language requests

into structured operation payloads.

---

# Self-Healing Architecture

The system uses deterministic, user-applied repair workflows.

Examples:

```txt
IF assignment_confidence < threshold
→ propose assignment rerank

IF sprint overload detected
→ propose sprint rebalance

IF dependency missing
→ propose dependency repair
```

Repair candidates are detected from persisted workspace warnings,
evaluation thresholds, and workspace structure. Applying a repair:
- validates the requested repair payload,
- performs a localized backend mutation,
- appends repair history and a safe reasoning summary,
- refreshes evaluation and validation outputs,
- persists the updated workspace,
- and returns the updated workspace state.

Repair API routes:
- `GET /api/workspace/{workspace_id}/repairs`
- `POST /api/workspace/{workspace_id}/repair`

The system intentionally avoids:
- autonomous recursive AI repair loops,
- agentic self-reflection systems,
- hidden repair execution,
- frontend-only repair mutation,
- and uncontrolled regeneration.

---

# Streaming Architecture

Real-time updates are streamed using:
- SSE
OR
- WebSockets

Streaming is used for:
- reasoning visibility,
- export progress,
- evaluation updates,
- and repair workflows.

---

# Storage Model

# ChromaDB

Collections:
- employees
- documents

Persisted locally.

---

# Local Files

Used for:
- logs
- docker configs
- environment variables
- optional employee seed data

---

# External Integrations

# LLM Providers

- Groq (primary)
- Ollama (fallback)

---

# Trello

Used for:
- board creation
- sprint list generation
- task card export

Export remains optional.
Trello credentials are runtime-provided per export request and are not stored in
workspace persistence, logs, export history, or frontend storage.

---

# Deployment Architecture

# Local Development

Docker Compose orchestrates:
- frontend
- backend

---

# Production Deployment

## Frontend

Vercel

## Backend

Render or Railway

## Domain

Cloudflare DNS

---

# Security Model

Phase 2 remains:
- single-user,
- MVP-grade,
- without authentication.

No sensitive long-term credential storage should occur.

Trello credentials remain runtime-provided.

---

# Invariants

1. All AI outputs must be structured and validated
2. Planner and Assigner remain isolated responsibilities
3. Evaluation remains lightweight and deterministic
4. Frontend contains no orchestration logic
5. Repair workflows must remain threshold-triggered
6. Conversational edits must resolve into structured operations
7. Workspace state is the single source of truth
8. Selective regeneration is preferred over full regeneration
9. The reasoning layer must not expose raw chain-of-thought
10. Retrieval remains lightweight and local-first
11. Export integrations remain optional
12. The system must remain deployable on free-tier infrastructure
