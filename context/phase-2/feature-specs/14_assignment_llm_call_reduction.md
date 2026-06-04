# Assignment LLM Call Reduction Spec

## Status

- Status: Proposed
- Date: 2026-06-04
- Scope: Backend assignment workflow only
- Primary goal: Reduce LLM calls per generate-plan request without reducing assignment accuracy or observability
- Current baseline from `logs/TaskForgeAI 2026-06-04.log`: 24 `LLMService` calls for one generate-plan request
- Target range after implementation: 2-5 `LLMService` calls for the same class of request

---

## Problem Statement

The current generate-plan pipeline makes excessive LLM calls during assignment.

Observed baseline for one request:

```txt
1 clarification transcript analysis call
1 planner generation call
11 assignment tie-break calls
11 assignment reasoning-summary calls
= 24 LLMService calls
```

Because Groq failed with `invalid_api_key`, each `LLMService` call also attempted:

```txt
1 failed Groq request
1 Ollama fallback request
```

Effective provider attempts:

```txt
24 Groq attempts
24 Ollama attempts
= 48 provider attempts
```

The main cost and latency issue is assignment:

```txt
11 tie-break calls + 11 reasoning calls = 22 assignment-related LLMService calls
```

The assignment layer should remain deterministic by default and should call the LLM only for unresolved ambiguity.

---

## Non-Negotiable Constraints

1. Do not add autonomous agents.
2. Do not add recursive assignment repair.
3. Do not add LLM-based evaluation, scoring, validation, or workload balancing.
4. Do not expose chain-of-thought, hidden prompts, or raw model reasoning.
5. Do not move assignment business logic into the frontend.
6. Do not change the public generate-plan API response shape unless explicitly required by a later task.
7. Do not remove Groq/Ollama fallback behavior.
8. Do not batch assignment calls as the primary solution for this task.
9. Do not use the LLM to produce reasoning summaries when deterministic evidence is sufficient.
10. Do not silently assign a candidate with poor role fit unless no better candidate exists.

---

## Desired Runtime Flow

Replace the current assignment flow:

```txt
retrieve candidates
-> score candidates
-> if margin < 0.15, call LLM tie-break
-> call LLM reasoning summary for each task
```

with:

```txt
retrieve candidates
-> deterministic profile scoring
-> role/category guardrails
-> workload-aware deterministic selection
-> deterministic reasoning summary
-> LLM tie-break only if still ambiguous
```

The clarification and planner LLM calls remain unchanged.

---

## Expected Call Count

For an 11-task request similar to the Clerk/Razorpay payload:

```txt
Clarification: 1 LLMService call
Planner: 1 LLMService call
Assignment tie-breaks: 0-3 LLMService calls
Reasoning summaries: 0 LLMService calls by default
```

Expected total:

```txt
2-5 LLMService calls
```

Hard acceptance limit for this workflow:

```txt
<= 6 LLMService calls for an 11-task plan unless more than 4 tasks have no compatible candidates
```

---

## Modules To Touch

Implement this as a bounded backend workflow change.

Allowed files/directories:

```txt
agents/assigner/
agents/assigner_agent.py
models/assignment.py
models/retrieval.py
tests/assigner/
tests/retrieval/
tests/orchestration/
docs/testing/
context/phase-2/progress-tracker.md
```

Possible new files:

```txt
agents/assigner/task_classifier.py
agents/assigner/profile_scorer.py
agents/assigner/deterministic_reasoning.py
agents/assigner/assignment_policy.py
tests/assigner/test_task_classifier.py
tests/assigner/test_profile_scorer.py
tests/assigner/test_deterministic_reasoning.py
tests/assigner/test_assignment_policy.py
```

Do not modify:

```txt
ui/
frontend components
Docker files
environment loaders
LLM provider plumbing
database service internals
```

---

## Data Inputs

The assignment decision receives one `TaskRetrievalResult`.

Required fields:

```txt
task_id
query_used
candidates[]
```

Each candidate must include:

```txt
employee_id
name
role
skills
availability
experience
semantic_score
skill_overlap_score
combined_score
metadata
```

The implementation must not assume employee names or IDs from `data/team.json`.

The implementation must work with any valid employee profile that follows the existing metadata contract.

---

## Task Classification

Add deterministic task classification before candidate selection.

### Output Contract

Create an internal dataclass:

```python
@dataclass(frozen=True)
class TaskClassification:
    primary_category: str
    matched_terms: list[str]
    required_profile_terms: list[str]
    preferred_roles: list[str]
    acceptable_roles: list[str]
```

Allowed `primary_category` values:

```txt
frontend
backend
qa
devops
cloud
security
data
product
design
ai
full_stack
unknown
```

### Classification Source Text

Use:

```txt
task title + task description + task epic_id + retrieval query
```

Lowercase and normalize punctuation before matching.

### Category Rules

Use deterministic keyword matching.

Frontend indicators:

```txt
frontend
client-side
client side
ui
ux
react
next js
next.js
typescript
javascript
tailwind
checkout flow
login flow
signup flow
components
embedded components
```

Backend indicators:

```txt
backend
server-side
server side
api
endpoint
fastapi
middleware
jwt
token validation
session validation
database
migration
webhook
order creation
signature verification
idempotency
```

QA indicators:

```txt
qa
test
tests
testing
unit test
integration test
end-to-end
e2e
playwright
selenium
cypress
regression
failure path
happy path
```

DevOps indicators:

```txt
devops
ci
ci/cd
pipeline
deployment
secret manager
secrets
environment variables
.env
key vault
terraform
docker
kubernetes
github actions
monitoring
alerting
logging
```

Cloud indicators:

```txt
cloud
aws
azure
key vault
secrets manager
monitoring
infrastructure
```

Security indicators:

```txt
security
owasp
pci
compliance
signature
threat
vulnerability
fraud
secret
secrets
auth
authentication
authorization
```

AI indicators:

```txt
ai
llm
rag
embedding
vector
prompt
model
agent
```

Design indicators:

```txt
design
figma
wireframe
prototype
usability
```

Product indicators:

```txt
product
acceptance criteria
roadmap
stakeholder
planning
scope
priority
```

### Category Precedence

When multiple categories match, use this precedence:

```txt
qa > frontend > backend > devops > cloud > security > ai > data > design > product > full_stack > unknown
```

Exception:

```txt
If both frontend and backend are strongly present, classify as full_stack.
```

Strongly present means at least:

```txt
2 frontend indicators and 2 backend indicators
```

### Role Mapping

Frontend:

```txt
preferred_roles = ["Frontend Engineer"]
acceptable_roles = ["Senior Full Stack Engineer", "Full Stack Engineer", "UX Designer"]
```

Backend:

```txt
preferred_roles = ["Backend Engineer", "Senior Backend Engineer"]
acceptable_roles = ["Senior Full Stack Engineer", "Full Stack Engineer", "AI Engineer"]
```

QA:

```txt
preferred_roles = ["QA Engineer", "QA Automation Engineer"]
acceptable_roles = ["Senior Full Stack Engineer", "Full Stack Engineer"]
```

DevOps:

```txt
preferred_roles = ["DevOps Engineer", "Senior DevOps Engineer"]
acceptable_roles = ["Cloud Engineer", "Security Engineer", "Senior Full Stack Engineer"]
```

Cloud:

```txt
preferred_roles = ["Cloud Engineer", "DevOps Engineer", "Senior DevOps Engineer"]
acceptable_roles = ["Security Engineer", "Senior Full Stack Engineer"]
```

Security:

```txt
preferred_roles = ["Security Engineer"]
acceptable_roles = ["Senior Backend Engineer", "Backend Engineer", "DevOps Engineer", "Senior DevOps Engineer"]
```

AI:

```txt
preferred_roles = ["AI Engineer", "Senior AI Engineer"]
acceptable_roles = ["Backend Engineer", "Senior Backend Engineer", "Data Scientist"]
```

Product:

```txt
preferred_roles = ["Product Manager", "Project Manager", "Business Analyst"]
acceptable_roles = ["Senior Full Stack Engineer"]
```

Design:

```txt
preferred_roles = ["UX Designer"]
acceptable_roles = ["Frontend Engineer", "Full Stack Engineer"]
```

Unknown:

```txt
preferred_roles = []
acceptable_roles = []
```

---

## Candidate Scoring

Add deterministic profile scoring after retrieval ranking.

### Output Contract

Create an internal dataclass:

```python
@dataclass(frozen=True)
class CandidateProfileScore:
    employee_id: str
    base_retrieval_score: float
    role_fit_score: float
    skill_fit_score: float
    availability_score: float
    experience_score: float
    workload_score: float
    final_score: float
    disqualified: bool
    disqualification_reason: str | None
    matched_terms: list[str]
```

### Score Components

Use the following weighted formula:

```txt
final_score =
  0.30 * base_retrieval_score
  + 0.30 * role_fit_score
  + 0.20 * skill_fit_score
  + 0.10 * availability_score
  + 0.05 * experience_score
  + 0.05 * workload_score
```

All component scores must be clamped to:

```txt
0.0 <= score <= 1.0
```

### Base Retrieval Score

Use existing `candidate.combined_score`.

```txt
base_retrieval_score = clamp(candidate.combined_score)
```

### Role Fit Score

```txt
1.00 if candidate.role exactly matches preferred_roles
0.75 if candidate.role exactly matches acceptable_roles
0.50 if primary_category == unknown
0.25 if candidate.role contains a broad compatible word
0.00 otherwise
```

Broad compatible words:

```txt
frontend -> frontend, full stack, ux
backend -> backend, full stack, ai
qa -> qa, test, automation, full stack
devops -> devops, cloud, security
cloud -> cloud, devops, security
security -> security, backend, devops
ai -> ai, data, backend
design -> ux, design, frontend
product -> product, project, business
```

### Skill Fit Score

Use extracted task terms and candidate profile terms.

Candidate profile text:

```txt
candidate.skills + candidate.role + candidate.metadata.additional_info
```

If the task has no required profile terms:

```txt
skill_fit_score = 0.5
```

Otherwise:

```txt
skill_fit_score = matched_required_terms / total_required_terms
```

Clamp to `0.0-1.0`.

### Availability Score

```txt
High -> 1.0
Medium -> 0.7
Low -> 0.35
Unknown/empty -> 0.5
```

### Experience Score

```txt
0 years -> 0.0
1-2 years -> 0.35
3-4 years -> 0.60
5-7 years -> 0.80
8+ years -> 1.0
```

### Workload Score

The first implementation may use neutral workload:

```txt
workload_score = 0.5
```

If current assignment workload is available in the same batch, use:

```txt
workload_score = 1.0 - assigned_story_points / max_allowed_story_points
```

Clamp to `0.0-1.0`.

Do not add persistent workload storage for this task.

---

## Guardrails And Disqualification

Disqualification is allowed only for obvious mismatch cases.

### Required Disqualification

Set `disqualified=True` when all are true:

```txt
primary_category != unknown
role_fit_score == 0.0
skill_fit_score < 0.25
```

### Do Not Disqualify

Do not disqualify if:

```txt
candidate.role is acceptable for the category
candidate.skill_fit_score >= 0.5
primary_category == unknown
all candidates would be disqualified
```

If all candidates would be disqualified:

```txt
keep all candidates
set disqualified=False
record policy note: "all_candidates_weak_fit"
```

### Example

For:

```txt
Task: Implement Client-Side Auth Components
Category: frontend
```

Backend-only candidate with no React, Next.js, TypeScript, JavaScript, frontend, or UI terms:

```txt
disqualified=True
reason="role_and_skill_mismatch"
```

Frontend or Full Stack candidate with React/Next.js:

```txt
disqualified=False
```

---

## Deterministic Selection Policy

After scoring candidates:

1. Remove disqualified candidates unless that would remove all candidates.
2. Sort by `final_score` descending.
3. Compute:

```txt
top_score = sorted_candidates[0].final_score
second_score = sorted_candidates[1].final_score if present else 0
score_margin = top_score - second_score
```

### Deterministic Assignment Conditions

Assign deterministically when any condition is true:

Condition A:

```txt
top_score >= 0.70
and role_fit_score >= 0.75
and skill_fit_score >= 0.40
```

Condition B:

```txt
top_score >= 0.62
and role_fit_score == 1.0
and skill_fit_score >= 0.50
```

Condition C:

```txt
score_margin >= 0.08
and top_score >= 0.58
and role_fit_score >= 0.75
```

Condition D:

```txt
only one non-disqualified candidate remains
and top_score >= 0.50
```

### LLM Tie-Break Conditions

Use LLM tie-break only when all are true:

```txt
at least 2 non-disqualified candidates remain
no deterministic assignment condition passed
top_score >= 0.45
```

### Fallback Assignment Conditions

If no candidates exist:

```txt
assignee = "UNASSIGNED"
method = "fallback_unassigned"
```

If candidates exist but all are weak:

```txt
assign top final_score candidate
method = "fallback_low_confidence"
llm_used = False
```

Do not call the LLM for candidates with `top_score < 0.45`; the model does not have enough quality signal to make a better choice.

---

## LLM Tie-Break Input

If LLM tie-break is required, send only the top 3 non-disqualified candidates.

Prompt input must include:

```json
{
  "task_id": "string",
  "task_description": "string",
  "task_category": "string",
  "required_profile_terms": ["string"],
  "candidates": [
    {
      "employee_id": "string",
      "name": "string",
      "role": "string",
      "skills": ["string"],
      "availability": "string",
      "experience": 0,
      "base_retrieval_score": 0.0,
      "role_fit_score": 0.0,
      "skill_fit_score": 0.0,
      "final_score": 0.0,
      "matched_terms": ["string"]
    }
  ]
}
```

Prompt constraints must say:

```txt
Select exactly one employee_id from candidates.
Prefer role fit over generic experience.
Prefer skill fit over generic availability.
Do not select a candidate with role_fit_score < 0.75 when another candidate has role_fit_score >= 0.75 and skill_fit_score >= 0.4.
Do not invent employee_id values.
Return only valid JSON.
```

Expected output:

```json
{
  "selected_employee_id": "string"
}
```

The existing validator must continue to reject IDs outside the candidate list.

---

## Deterministic Reasoning Summary

Do not call the LLM for assignment reasoning by default.

Generate deterministic summaries using this template:

```txt
Assigned to {name} based on {role_phrase}{skill_phrase}{availability_phrase}.
```

### Template Rules

`role_phrase`:

```txt
their {role} role
```

`skill_phrase`:

```txt
 and matching {skill_1}, {skill_2}, and {skill_3} skills
```

Use at most 3 matched terms.

If no matched terms:

```txt
 and the strongest available profile match
```

`availability_phrase`:

```txt
 with high availability
```

Only include availability phrase when availability is `High`.

### Length Limit

The summary must be at most:

```txt
150 characters
```

If the generated summary exceeds 150 characters, use fallback:

```txt
Assigned to {name} based on {role} fit and relevant profile signals.
```

If still too long, use:

```txt
Assigned to {name} based on the strongest profile match.
```

### Examples

Frontend:

```txt
Assigned to Pooja Chatterjee based on their Frontend Engineer role and matching React, Next.js, and TypeScript skills.
```

Backend:

```txt
Assigned to Priya Verma based on their Senior Backend Engineer role and matching Python, FastAPI, and REST APIs skills.
```

QA:

```txt
Assigned to Ritika Jain based on their QA Automation Engineer role and matching Playwright and Test Automation skills.
```

DevOps:

```txt
Assigned to Rohan Gupta based on their DevOps Engineer role and matching Docker, Terraform, and GitHub Actions skills.
```

---

## Assignment Metadata

Extend internal assignment metadata if needed.

Do not change API response unless required later.

Recommended internal metadata fields:

```txt
selection_method
candidates_evaluated
top_candidate_score
score_margin
llm_used
task_category
role_fit_score
skill_fit_score
final_assignment_score
disqualified_candidate_count
```

If public models are changed, update:

```txt
models/assignment.py
models/workspace/workspace_state_schema.py
docs/api-contracts.md
ui/react-app/src/types/
```

Avoid public model changes in the first implementation.

---

## Logging Requirements

Add structured logs at assignment decision time.

Required logs:

```txt
Task {task_id} classified as {primary_category}; terms={terms}
Task {task_id} candidate {employee_id} scored final={final_score} role={role_fit_score} skill={skill_fit_score}
Task {task_id} assigned deterministically to {employee_id}; method={method}
Task {task_id} requires LLM tie-break; reason={reason}; candidates={candidate_ids}
Task {task_id} assignment fallback; reason={reason}; employee_id={employee_id}
Task {task_id} deterministic reasoning generated
```

Do not log:

```txt
secrets
raw transcript
full prompts in production
LLM hidden reasoning
```

---

## Validation And Warning Behavior

Existing validation should continue to work.

Low-confidence warnings should still be generated from deterministic evaluation results.

Do not suppress warnings just because assignments are deterministic.

Expected improvements:

```txt
fewer low-confidence assignment warnings
retrieval precision unchanged or improved
assignment confidence improved
fewer assignment-stage LLM calls
```

---

## Test Requirements

Add or update tests before considering implementation complete.

### Task Classification Tests

Required cases:

```txt
Next.js React signup task -> frontend
FastAPI auth endpoint task -> backend
Playwright e2e task -> qa
Azure Key Vault secrets task -> devops or cloud
Webhook signature verification task -> backend
PCI compliance/security review task -> security
Mixed frontend/backend task with 2+ indicators each -> full_stack
Unknown vague task -> unknown
```

### Candidate Scoring Tests

Required cases:

```txt
Frontend task gives Frontend Engineer role_fit_score 1.0
Frontend task gives Backend Engineer role_fit_score 0.0 unless matching frontend skills exist
Full Stack candidate is acceptable for frontend and backend
High availability scores 1.0
Medium availability scores 0.7
Low availability scores 0.35
8+ years experience scores 1.0
3-4 years experience scores 0.60
```

### Disqualification Tests

Required cases:

```txt
Backend-only candidate disqualified for frontend task with no frontend skills
Backend candidate not disqualified for backend task
Full Stack candidate not disqualified for frontend task
No disqualification when primary_category is unknown
All candidates weak means no candidates are removed
```

### Selection Policy Tests

Required cases:

```txt
Clear role and skill match assigns deterministically
Top role fit 1.0 and skill fit >= 0.5 assigns deterministically
Large margin assigns deterministically
Ambiguous strong candidates triggers LLM tie-break
No candidates returns UNASSIGNED
Weak candidates do not call LLM and use fallback_low_confidence
```

### Reasoning Tests

Required cases:

```txt
Reasoning summary generated without LLM
Reasoning summary includes role
Reasoning summary includes up to 3 matched skills
Reasoning summary stays <= 150 characters
Long names/roles use fallback template
```

### Integration Tests

Create an assigner-level integration test using a Clerk/Razorpay-like set of tasks.

Expected assignment categories:

```txt
Client-Side Auth Components -> frontend/full-stack candidate, not backend-only candidate
Backend Token Validation Endpoint -> backend/full-stack candidate
Create Order Backend Endpoint -> backend/full-stack candidate
Webhook Handler -> backend/security-compatible candidate
Client-Side Checkout Flow -> frontend/full-stack candidate
E2E Test Suite -> QA candidate
Monitoring and Alerting -> DevOps/Cloud candidate
```

Expected LLM usage in the integration test:

```txt
<= 3 tie-break calls
0 reasoning-summary calls
```

Use fake LLM services in tests. Do not call real Groq or Ollama in tests.

---

## Acceptance Criteria

Implementation is complete only when all criteria pass:

1. Full backend pytest suite passes.
2. Assignment test suite includes classifier, scorer, policy, and reasoning coverage.
3. Clerk/Razorpay integration-style assignment test shows `TASK-002` assigned to a frontend or full-stack candidate.
4. Assignment reasoning summaries are generated without LLM calls by default.
5. Assignment LLM tie-break calls are reduced from one per task to only ambiguous cases.
6. Generate-plan request with 11 tasks should require no more than 6 total `LLMService` calls unless more than 4 tasks lack compatible candidates.
7. Logs include deterministic assignment reasons and LLM tie-break reasons.
8. No frontend code changes are required.
9. No public API response shape changes are required.
10. `context/phase-2/progress-tracker.md` is updated after implementation.

---

## Manual Verification Checklist

Run the same Clerk/Razorpay payload after implementation.

Check logs:

```txt
Count "LLM service completed"
Count "requires LLM tie-breaking"
Count "LLM reasoning generated"
Count "reasoning generation failed"
```

Expected:

```txt
LLM service completed: 2-6
requires LLM tie-breaking: 0-3
LLM reasoning generated: 0
reasoning generation failed: 0
```

Check response:

```txt
assignment_confidence >= 0.65
retrieval_precision >= previous baseline of 0.436 when using same team data
low-confidence warnings fewer than or equal to previous baseline of 5
frontend auth task assigned to frontend or full-stack candidate
E2E test task assigned to QA or QA automation candidate
monitoring task assigned to DevOps or Cloud candidate
```

---

## Implementation Order

Follow this order exactly:

1. Add task classifier.
2. Add candidate profile scorer.
3. Add assignment policy.
4. Add deterministic reasoning generator or update existing `ReasoningGenerator` to prefer deterministic summaries.
5. Wire policy into `AssignerAgent.assign_single`.
6. Keep existing LLM tie-break as fallback only.
7. Add tests for each new unit.
8. Add integration-style assigner test.
9. Run focused assigner tests.
10. Run full backend pytest suite.
11. Update progress tracker.

Do not start with prompt changes.
Do not start with batching.
Do not start with frontend changes.

---

## Known Risks

Risk: Deterministic rules may be too strict.

Mitigation:

```txt
Never disqualify all candidates.
Use fallback_low_confidence instead of hard failure.
Keep validation warnings visible.
```

Risk: Role titles vary across organizations.

Mitigation:

```txt
Use broad compatible words in addition to exact role names.
Keep role mappings centralized in one module.
```

Risk: Skill terms miss new technologies.

Mitigation:

```txt
Use existing curated profile term extraction.
Add new terms through tests when real payloads expose gaps.
```

Risk: Reduced LLM usage could reduce perceived intelligence.

Mitigation:

```txt
Improve deterministic reasoning summaries and logs.
Expose summarized reasoning artifacts, not hidden chain-of-thought.
```

---

## Explicit Non-Goals

This spec does not implement:

```txt
batch LLM tie-break calls
batch LLM reasoning calls
new LLM provider selection
prompt-only assignment improvements
graph RAG
hybrid retrieval
multi-agent assignment
autonomous repair
frontend UI changes
public API schema changes
persistent workload history
organization-specific custom role configuration UI
```

---

## Definition Of Done

The assignment layer should be mostly deterministic, explainable, and cheap.

For normal generate-plan requests:

```txt
LLM handles transcript clarification and sprint planning.
Deterministic code handles assignment selection, scoring, workload heuristics, and reasoning summaries.
LLM tie-break is reserved for genuinely ambiguous high-quality candidate sets.
```

The implementation should improve:

```txt
latency
cost
assignment consistency
fallback model resilience
debuggability
```

without reducing:

```txt
assignment accuracy
evaluation visibility
warning quality
workspace state consistency
```
