# AI Workflow Rules — Phase 2

## Approach

Build TaskForge AI Phase 2 incrementally using a
spec-driven and workflow-oriented development process.

All implementation must follow:
- `project-overview.md`
- `architecture-context.md`
- `ui-context.md`
- `progress-tracker.md`

These context files define:
- product goals,
- architecture boundaries,
- workflow behavior,
- evaluation logic,
- UI responsibilities,
- and system invariants.

Always implement against the documented specifications.

Do not invent:
- autonomous behaviors,
- hidden workflows,
- orchestration logic,
- or AI capabilities not explicitly defined in the context files.

Phase 2 prioritizes:
- controlled intelligence,
- deterministic validation,
- explainable workflows,
- lightweight orchestration,
- and maintainable modularity.

---

# Core Development Philosophy

## Controlled Intelligence Over Autonomous Systems

TaskForge AI is not an autonomous multi-agent system.

The platform should behave like:
- an AI planning copilot,
- an evaluation-assisted workspace,
- and a transparent delivery-planning system.

Avoid implementing:
- recursive agent loops,
- uncontrolled self-reflection,
- autonomous replanning systems,
- or hidden reasoning chains.

AI should primarily handle:
- interpretation,
- planning,
- conversational interaction,
- and reasoning summaries.

Deterministic logic should handle:
- validation,
- scoring,
- balancing,
- warnings,
- operations,
- and repair workflows.

---

# Scoping Rules

- Work on one bounded workflow unit at a time
- Prefer independently testable workflow slices
- Avoid large cross-system implementation jumps
- Keep orchestration changes isolated
- Keep evaluation logic deterministic and explainable
- Avoid coupling unrelated planning systems together

Every implementation unit should be:
- testable,
- reviewable,
- and reversible.

---

# Preferred Development Order

Implement features in the following order unless explicitly overridden:

1. Workspace foundation
2. Orchestration layer
3. Planning workflows
4. Evaluation system
5. Warning system
6. Conversational editing
7. Repair workflows
8. Voice interaction
9. Export workflows
10. Deployment stabilization

Do not implement advanced repair or editing logic
before the evaluation and validation systems exist.

---

# When to Split Work

Split implementation work if it combines:

- Frontend rendering and backend orchestration changes
- Planning logic and evaluation logic
- Conversational editing and regeneration logic
- Export workflows and validation workflows
- Voice interaction and reasoning systems
- Multiple unrelated API routes
- Multiple independent workflow stages
- Changes that cannot be validated independently
- Behavior not clearly defined in context files

If an implementation step cannot be verified end-to-end
within a narrow scope, split it further.

---

# Workflow Isolation Rules

The following systems must remain independently callable:

- generate_plan()
- evaluate_plan()
- validate_plan()
- repair_plan()
- edit_plan()
- export_plan()

Do not tightly couple these workflows together.

Avoid:
- hidden side effects,
- implicit regeneration,
- and chained orchestration behaviors.

---

# Workspace State Rules

Phase 2 uses persistent mutable workspace state.

All planning operations must update the centralized
workspace state object.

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

The workspace state is the single source of truth.

Do not create parallel state systems.

---

# Conversational Editing Rules

All conversational edits must resolve into structured
operations.

Allowed examples:
- MOVE_TASK
- CHANGE_ASSIGNEE
- SPLIT_TASK
- CHANGE_PRIORITY
- REGENERATE_SPRINT

Avoid unrestricted natural-language regeneration.

The conversational layer should:
1. Parse intent
2. Map to operations
3. Validate operations
4. Mutate workspace state
5. Re-run affected evaluation checks

---

# Evaluation System Rules

Evaluation must remain:
- lightweight,
- deterministic,
- explainable,
- and low-cost.

Preferred evaluation methods:
- weighted scoring,
- heuristic validation,
- retrieval overlap,
- skill matching,
- workload analysis.

Avoid:
- recursive LLM judges,
- multi-pass AI evaluators,
- autonomous critique loops,
- and expensive evaluation pipelines.

---

# Repair Workflow Rules

Repair workflows must be:
- threshold-triggered,
- deterministic,
- localized,
- and observable.

Examples:
- reranking employees
- sprint rebalance
- dependency repair
- selective regeneration

Avoid:
- autonomous recursive repair loops
- uncontrolled regeneration
- hidden repair execution

Selective regeneration is preferred over full regeneration.

---

# Reasoning Visibility Rules

The system should expose:
- workflow progress,
- assignment rationale,
- evaluation summaries,
- validation outcomes,
- and repair actions.

The system must NOT expose:
- raw chain-of-thought,
- hidden prompts,
- internal reasoning traces,
- or unrestricted AI deliberation.

Reasoning visibility should improve:
- trust,
- transparency,
- and perceived intelligence.

---

# RAG & Retrieval Rules

Keep retrieval architecture lightweight.

Allowed:
- semantic retrieval
- metadata filtering
- skill overlap matching
- local vector search

Avoid:
- graph RAG
- hybrid search pipelines
- reranking systems
- memory graphs
- distributed vector infrastructure

ChromaDB remains the default local vector store.

---

# Frontend Rules

Frontend responsibilities include:
- rendering,
- interaction,
- streaming updates,
- conversational UI,
- and workspace visualization.

Frontend must NOT contain:
- orchestration logic,
- evaluation logic,
- repair logic,
- or business-critical validation.

The frontend should behave as:
- an interactive planning workspace,
- not a chatbot interface.

---

# Streaming Rules

Streaming should be used for:
- reasoning visibility,
- export progress,
- evaluation updates,
- and workflow progression.

Streaming should improve:
- perceived responsiveness,
- transparency,
- and AI visibility.

Avoid unnecessary real-time complexity.

---

# Deployment Rules

The system must remain deployable using:
- Docker,
- free-tier infrastructure,
- and lightweight hosting.

Preferred stack:
- Vercel (frontend)
- Render or Railway (backend)
- Cloudflare DNS (domain)

Avoid:
- Kubernetes
- distributed orchestration
- enterprise observability systems
- expensive infrastructure dependencies

---

# Protected Files

Do not modify the following unless explicitly instructed:

- `/frontend/components/ui/*`
- generated UI library components
- Docker base configurations
- environment variable loaders
- third-party library internals

---

# Keeping Docs in Sync

Update the relevant context files whenever changes occur to:

- architecture boundaries
- orchestration flow
- evaluation logic
- repair workflows
- workspace state structure
- retrieval behavior
- conversational editing operations
- deployment strategy
- UI interaction model
- workflow invariants

Documentation must evolve alongside implementation.

---

# Handling Missing Requirements

- Do not invent undefined workflow behavior
- Do not assume hidden orchestration logic
- Resolve ambiguities in context files first
- Add unresolved questions to `progress-tracker.md`
- Avoid speculative implementations

If behavior is unclear:
1. Clarify architecture intent
2. Update context files
3. Then implement

---

# Before Moving to the Next Workflow Unit

1. The current workflow works end-to-end
2. No architecture invariant was violated
3. Workspace state remains valid
4. Evaluation and warnings still function correctly
5. No hidden orchestration side effects exist
6. Relevant documentation is updated
7. `npm run build` passes
8. Docker setup still works
9. Streaming workflows remain stable
10. Existing workflow units are not broken

---

# Non-Negotiable Invariants

1. All AI outputs must be structured and validated
2. Planner and Assigner remain isolated responsibilities
3. Evaluation remains deterministic and explainable
4. Workspace state is the single source of truth
5. Conversational edits must resolve into operations
6. Repair workflows must remain threshold-triggered
7. Selective regeneration is preferred over full regeneration
8. The frontend must not contain orchestration logic
9. The reasoning layer must not expose chain-of-thought
10. The system must remain deployable on free-tier infrastructure
11. Retrieval must remain lightweight and local-first
12. Export integrations must remain optional
13. The platform must remain maintainable by a solo developer