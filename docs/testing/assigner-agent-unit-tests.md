# Assigner Agent Unit Tests

## Scope

These tests live under `tests/assigner/` and cover the Phase 2 Assigner Agent backend artifacts without API, orchestration, workload validation, evaluation, repair, or frontend integration.

## Covered Components

- `CandidateEvaluator`
- `AssigneeSelector`
- `ReasoningGenerator`
- `AssignerAgent.assign_single`
- `AssignerAgent.assign_batch`

## Verified Behavior

- Single-candidate and clear-winner assignments are deterministic.
- Close candidate scores invoke LLM tie-breaking through the existing LLM service contract.
- Invalid LLM tie-break responses fall back safely to the top retrieved candidate.
- Empty candidate lists produce `UNASSIGNED`.
- Deterministic reasoning uses concise template summaries.
- LLM reasoning summaries are schema-validated and capped at 150 characters.
- Batch assignment isolates per-task failures and records `failed_task_ids`.
- Selection metadata records method, evaluated candidates, top score, score margin, and LLM usage.

## Verification Command

```bash
python -m pytest tests/clarification tests/planner tests/retrieval tests/assigner
```

Latest verified result on 2026-06-02:

```txt
75 passed
```
