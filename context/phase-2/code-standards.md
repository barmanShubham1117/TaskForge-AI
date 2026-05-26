# Code Standards — Phase 2

# General

- Keep modules small, isolated, and single-purpose
- Prefer deterministic logic over AI-driven control flow
- Fix root causes instead of layering temporary workarounds
- Avoid hidden orchestration behavior or implicit side effects
- Keep planning, evaluation, validation, repair, and export systems separated
- Avoid tightly coupling unrelated workflow layers
- Prefer readability and maintainability over abstraction-heavy patterns
- Every workflow unit should be independently testable
- All AI-generated outputs must be validated before use
- Prefer explicitness over "magic" architecture
- Avoid premature optimization and speculative scalability
- Design all systems for solo-developer maintainability

---

# TypeScript

- TypeScript strict mode is required throughout the frontend
- Avoid `any` unless absolutely unavoidable
- Prefer explicit interfaces and typed models
- Validate all unknown external input at system boundaries
- Shared types should live in `/types`
- Use discriminated unions for operation payloads
- Keep component props explicitly typed
- Avoid deeply nested generic abstractions
- Prefer predictable response models over flexible dynamic structures
- Frontend state must remain serializable

---

# React + Vite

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

# Frontend Architecture

- The frontend is an interactive planning workspace, not a chatbot
- Frontend responsibilities:
  - rendering
  - interaction
  - streaming visualization
  - conversational UI
  - workspace updates

- Frontend must NOT contain:
  - orchestration logic
  - repair logic
  - evaluation calculations
  - assignment algorithms
  - business-critical validation

- API calls should be isolated inside `/services`
- Reusable logic should be isolated inside `/hooks`
- Keep UI layers modular and independently reusable

---

# Styling

- Use TailwindCSS utility-first styling
- Avoid inline styles unless dynamically required
- Use consistent spacing and typography scales
- Avoid hardcoded magic values
- Use semantic color tokens where possible
- Prefer responsive layouts from the beginning
- Keep animation subtle and performance-friendly
- Prioritize clarity over visual complexity
- Maintain consistent border radius and shadow scales
- Avoid excessive animation libraries

---

# Streaming UI Rules

- Streaming updates should be progressive and lightweight
- Stream only meaningful workflow progress updates
- Avoid excessive rerenders during streaming
- Use optimistic UI updates cautiously
- Keep reasoning visibility readable and structured
- Avoid exposing raw chain-of-thought content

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
- API routes should never directly call retrieval or repair logic without orchestration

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

Avoid inconsistent response contracts across routes.

---

# Orchestration Standards

- Central orchestration must control all workflow execution
- The following workflows must remain isolated:
  - generate_plan()
  - evaluate_plan()
  - validate_plan()
  - repair_plan()
  - edit_plan()
  - export_plan()

- Avoid chaining hidden side effects across workflows
- Workflow execution should remain traceable and observable
- Prefer explicit pipeline progression over dynamic autonomous routing

---

# Workspace State Rules

- Workspace state is the single source of truth
- All mutations must occur through controlled operations
- Avoid duplicated or mirrored state systems
- Keep state serializable and predictable
- Persist only necessary planning state
- Operation history must remain append-only
- Avoid mutating nested structures directly
- Prefer immutable update patterns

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

---

# Conversational Editing Standards

- Conversational requests must resolve into structured operations
- Avoid unrestricted natural-language plan rewriting
- All operations must be validated before execution
- Supported operations should remain explicit and enumerable
- Operation execution should remain deterministic
- Regeneration should remain localized whenever possible

Examples:
- MOVE_TASK
- CHANGE_ASSIGNEE
- SPLIT_TASK
- CHANGE_PRIORITY
- REGENERATE_SPRINT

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

Prefer:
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

- Keep retrieval architecture local-first
- ChromaDB remains the default vector store
- Use lightweight semantic retrieval only
- Prefer metadata filtering over complex reranking
- Chunk employee profiles consistently
- Keep retrieval explainable and debuggable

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
- Prompts should remain modular and versionable
- Avoid prompt duplication across services
- Keep prompts deterministic where possible
- Avoid deeply nested AI orchestration chains
- Minimize token usage wherever possible
- Use AI primarily for:
  - planning
  - interpretation
  - reasoning summaries
  - conversational interaction

Do not use AI for:
- deterministic scoring
- validation
- balancing
- infrastructure orchestration

---

# Logging Standards

- Log workflow stages clearly
- Keep logs structured and readable
- Avoid excessive verbose logging in production
- Log:
  - orchestration stages
  - repair triggers
  - evaluation outcomes
  - export operations
  - streaming failures

Do not log:
- sensitive credentials
- raw secrets
- large transcript payloads unnecessarily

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

- Optimize for responsiveness over raw throughput
- Prefer incremental updates over full recomputation
- Use selective regeneration whenever possible
- Avoid unnecessary LLM calls
- Avoid unnecessary embedding recomputation
- Keep frontend rerenders minimal
- Avoid premature caching complexity

---

# File Organization

## `/frontend`

Contains:
- React UI
- workspace rendering
- interaction layers
- hooks
- frontend services
- streaming UI

---

## `/backend/api`

Contains:
- FastAPI routes
- request handlers
- response contracts
- streaming endpoints

---

## `/backend/orchestrator`

Contains:
- centralized workflow orchestration
- pipeline coordination
- workflow execution management

---

## `/backend/planner`

Contains:
- sprint generation logic
- planning prompts
- task decomposition workflows

---

## `/backend/assigner`

Contains:
- employee assignment logic
- candidate ranking
- workload-aware allocation

---

## `/backend/evaluation`

Contains:
- confidence scoring
- retrieval quality checks
- workload analysis
- sprint balance evaluation

---

## `/backend/validators`

Contains:
- dependency validation
- warning generation
- planning consistency checks

---

## `/backend/operations`

Contains:
- conversational operation handlers
- workspace mutations
- regeneration triggers

---

## `/backend/reasoning`

Contains:
- reasoning summaries
- streaming workflow updates
- assignment explanations

---

## `/backend/exporters`

Contains:
- Trello export logic
- export transformation pipelines

---

## `/backend/retrieval`

Contains:
- ChromaDB interaction
- embedding workflows
- semantic retrieval logic

---

## `/backend/models`

Contains:
- Pydantic schemas
- typed workflow models
- request and response models

---

## `/backend/services`

Contains:
- reusable infrastructure services
- LLM wrappers
- embedding services
- external integrations

---

## `/backend/utils`

Contains:
- small reusable utility helpers only

Avoid placing business logic here.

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
9. `npm run build` passes
10. Docker setup still functions correctly
11. Existing APIs remain backward compatible where required
12. No uncontrolled orchestration side effects were introduced