# Code Standards — Phase 2

# General

- Keep modules small, isolated, and single-purpose
- Extend the existing architecture incrementally instead of restructuring aggressively
- Prefer additive modularity over large-scale rewrites
- Fix root causes instead of layering temporary workarounds
- Avoid hidden orchestration behavior or implicit side effects
- Keep planning, evaluation, validation, repair, and export systems separated
- Avoid tightly coupling unrelated workflow layers
- Prefer readability and maintainability over abstraction-heavy patterns
- Every workflow unit should be independently testable
- All AI-generated outputs must be validated before use
- Prefer explicitness over “magic” architecture
- Avoid premature optimization and speculative scalability
- Design all systems for solo-developer maintainability

---

# Python Standards

- Use Python 3.11+ features consistently
- Use type hints wherever practical
- Prefer Pydantic models for structured contracts
- Keep FastAPI routes thin and orchestration-focused
- Avoid large utility/helper files
- Use dependency injection sparingly and only where beneficial
- Prefer explicit imports over wildcard imports
- Keep async usage intentional and limited to I/O workflows
- Avoid deeply nested inheritance hierarchies
- Prefer composition and service isolation

---

# TypeScript Standards

- TypeScript strict mode is required
- Avoid `any` unless absolutely unavoidable
- Prefer explicit interfaces and typed models
- Shared types should live in `/types`
- Validate unknown external input at system boundaries
- Keep component props explicitly typed
- Avoid deeply nested generic abstractions
- Frontend state must remain serializable

---

# React + Vite Standards

- Use functional React components only
- Prefer composition over inheritance
- Keep components presentation-focused
- Keep business logic outside UI components
- Use hooks for reusable UI behavior only
- Avoid excessive global state usage
- Keep workspace state updates centralized
- Avoid deeply nested prop drilling
- Use lazy loading only when necessary
- Keep routing lightweight and predictable

---

# Backend Architecture Standards

The backend structure should evolve incrementally from
the existing Phase 1 architecture.

Do NOT perform unnecessary large-scale restructuring.

Existing structure:

```txt
app/
ui/
agents/
services/
rag/
tools/
integrations/
models/
data/
logs/
```

Phase 2 extends this structure instead of replacing it.

Recommended evolution:

```txt
app/
  api/
  orchestration/
  validators/
  evaluation/
  operations/
  reasoning/
  streaming/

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
  retrieval_tools/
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
```

Avoid unnecessary architectural churn.

---

# Frontend Architecture Standards

The frontend is an interactive planning workspace,
not a chatbot interface.

Frontend responsibilities:
- rendering
- interaction
- streaming visualization
- conversational UI
- workspace updates

Frontend must NOT contain:
- orchestration logic
- repair logic
- evaluation calculations
- assignment algorithms
- business-critical validation

API calls should be isolated inside `/services`.

Reusable UI logic should be isolated inside `/hooks`.

---

# Styling Standards

- Use TailwindCSS utility-first styling
- Avoid inline styles unless dynamically required
- Use semantic color tokens
- Avoid hardcoded hex values
- Use consistent spacing and typography scales
- Prioritize clarity over visual complexity
- Maintain consistent border radius and shadow scales
- Keep animation subtle and performance-friendly
- Avoid excessive animation libraries

---

# FastAPI Standards

- Keep routes thin and orchestration-focused
- Business logic belongs in services or workflow layers
- Every route should have a single responsibility
- Validate request payloads before processing
- Use typed Pydantic request and response models
- Return predictable response structures
- Avoid hidden mutations inside routes
- Keep streaming routes isolated from standard request-response routes
- API routes should not directly call repair or retrieval logic without orchestration

---

# API Response Standards

All API responses should follow predictable structures.

Recommended pattern:

```json
{
  "success": true,
  "data": {},
  "warnings": [],
  "errors": [],
  "metadata": {}
}
```

Avoid inconsistent response contracts.

---

# Orchestration Standards

Central orchestration controls workflow execution.

The following workflows must remain isolated:

- generate_plan()
- evaluate_plan()
- validate_plan()
- repair_plan()
- edit_plan()
- export_plan()

Avoid:
- hidden side effects
- implicit regeneration
- uncontrolled workflow chaining

Workflow execution should remain:
- observable
- debuggable
- deterministic

---

# Workspace State Rules

Workspace state is the single source of truth.

All mutations must occur through controlled operations.

Avoid:
- duplicated state systems
- parallel workspace models
- uncontrolled direct mutations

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

Operation history should remain append-only.

---

# Conversational Editing Standards

Conversational requests must resolve into structured operations.

Examples:
- MOVE_TASK
- CHANGE_ASSIGNEE
- SPLIT_TASK
- CHANGE_PRIORITY
- REGENERATE_SPRINT

Avoid unrestricted natural-language rewriting.

Operation execution should remain:
- deterministic
- observable
- localized

Selective regeneration is preferred over full regeneration.

---

# Evaluation Standards

Evaluation logic must remain:
- lightweight
- explainable
- deterministic
- low-cost

Preferred methods:
- heuristic scoring
- weighted confidence systems
- retrieval overlap scoring
- workload analysis
- dependency validation

Avoid:
- recursive AI evaluators
- multi-agent judging
- expensive LLM evaluation chains
- hidden scoring logic

---

# Repair Workflow Standards

Repair systems must:
- remain threshold-triggered
- remain observable
- remain deterministic
- remain localized

Preferred:
- reranking
- rebalance operations
- selective regeneration
- dependency repair

Avoid:
- autonomous recursive repair loops
- uncontrolled regeneration
- self-modifying orchestration systems

---

# RAG & Retrieval Standards

Keep retrieval architecture lightweight.

Allowed:
- semantic retrieval
- metadata filtering
- skill overlap matching
- local vector search

ChromaDB remains the default vector store.

Avoid:
- graph RAG
- hybrid retrieval pipelines
- distributed vector infrastructure
- memory graphs
- retrieval overengineering

---

# LLM Usage Standards

- All LLM outputs must be validated before use
- Prefer structured JSON outputs
- Prompts should remain modular and reusable
- Avoid prompt duplication across services
- Keep prompts deterministic where possible
- Minimize token usage wherever practical

Use AI primarily for:
- planning
- interpretation
- reasoning summaries
- conversational interaction

Do NOT use AI for:
- deterministic scoring
- validation
- balancing
- infrastructure orchestration

---

# Streaming Standards

Streaming should be used for:
- reasoning visibility
- export progress
- evaluation updates
- workflow progression

Streaming should improve:
- perceived responsiveness
- transparency
- and AI visibility

Avoid unnecessary real-time complexity.

---

# Logging Standards

- Log workflow stages clearly
- Keep logs structured and readable
- Avoid excessive verbose logging in production

Log:
- orchestration stages
- repair triggers
- evaluation outcomes
- export operations
- streaming failures

Do NOT log:
- secrets
- credentials
- large raw transcript payloads unnecessarily

---

# Error Handling Standards

- Fail gracefully whenever possible
- Return actionable error messages
- Avoid silent failures
- Streaming failures should degrade safely
- Evaluation failures should not crash planning
- Export failures should not invalidate workspace state
- Prefer recoverable workflows over hard crashes

---

# Performance Standards

- Optimize for responsiveness over throughput
- Prefer incremental updates over full recomputation
- Use selective regeneration whenever possible
- Avoid unnecessary LLM calls
- Avoid unnecessary embedding recomputation
- Keep frontend rerenders minimal
- Avoid premature caching complexity

---

# File Organization

## `app/`

Contains:
- FastAPI app
- orchestration
- evaluation
- validators
- operations
- streaming workflows
- reasoning systems

---

## `ui/`

Contains:
- React frontend
- workspace rendering
- interaction layers
- streaming UI
- conversational interfaces

---

## `agents/`

Contains:
- planner workflows
- assigner workflows
- clarification workflows

Avoid adding excessive agent types.

---

## `services/`

Contains:
- reusable infrastructure services
- LLM wrappers
- embeddings
- workspace services
- evaluation services
- repair services

---

## `rag/`

Contains:
- retrieval logic
- ingestion workflows
- ranking logic

Keep retrieval lightweight.

---

## `tools/`

Contains:
- reusable helper tools
- validation tools
- retrieval tools
- assignment tools

Avoid placing orchestration logic here.

---

## `integrations/`

Contains:
- Trello integration
- future optional external integrations

---

## `models/`

Contains:
- Pydantic schemas
- workspace models
- evaluation models
- operation models
- sprint models

---

## `data/`

Contains:
- seed employee data
- local development data
- optional ingestion assets

---

## `logs/`

Contains:
- structured runtime logs
- workflow execution logs
- export logs

---

# Protected Areas

Do not modify unless explicitly required:

- generated UI component libraries
- Docker base configurations
- third-party library internals
- environment variable loaders
- deployment boilerplate

---

# Before Merging Any Workflow Unit

1. The workflow works end-to-end
2. Existing workflows remain functional
3. No architecture invariant was violated
4. Workspace state remains valid
5. Evaluation still produces valid outputs
6. Warnings remain synchronized
7. Streaming behavior still works
8. TypeScript strict mode passes
9. Backend validation still passes
10. Docker setup still functions correctly
11. Existing APIs remain backward compatible where required
12. No uncontrolled orchestration side effects were introduced
13. The architecture remains maintainable for solo development