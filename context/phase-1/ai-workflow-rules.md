# AI Workflow Rules

## Approach

Build TaskForge AI incrementally using a spec-driven workflow.

This project is structured around:
- Context files (this folder)
- Modular services (LLM, RAG, agents)
- Strict JSON outputs

All implementation MUST follow:
- Defined architecture
- Defined input/output contracts
- Defined feature scope

Do NOT implement behavior outside these specs.

---

## Scoping Rules

- Work on ONE feature at a time
- Each feature must be:
  - Testable independently
  - Verifiable via API or UI
- Avoid combining:
  - RAG + UI + Agents in one step

---

## Feature Units (Order)

1. LLM Task Extraction
2. Sprint Generation
3. RAG Retrieval (team + docs)
4. Assignment Agent
5. JSON Export
6. UI Integration

---

## When to Split Work

Split if:
- LLM logic + retrieval logic are mixed
- API + UI changes are combined
- Output format is unclear or changing

If it cannot be tested in isolation → split it.

---

## Handling Missing Requirements

- Do NOT guess task logic or assignment rules
- If unclear:
  → Add to `progress-tracker.md` under Open Questions
- Resolve BEFORE coding

---

## Protected Areas

Do not modify:
- Vector DB schema without updating architecture.md
- Output JSON schema once defined
- Agent responsibilities (Planner vs Assigner)

---

## Output Contract Rule (CRITICAL)

ALL AI outputs MUST:
- Be strict JSON
- Match predefined schema
- Be parseable without cleanup

If output breaks → FIX PROMPT, not post-processing

---

## Keeping Docs in Sync

Update context files when:
- RAG pipeline changes
- Agent responsibilities change
- Storage model changes
- Output schema evolves

---

## Before Moving Forward

1. Feature works end-to-end via API
2. JSON output is valid
3. No architecture rule violated
4. progress-tracker.md updated