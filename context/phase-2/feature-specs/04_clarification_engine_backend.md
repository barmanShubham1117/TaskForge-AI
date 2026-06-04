# Feature Specification
# TaskForge AI — Phase 2
# Task 4: Clarification Engine (Backend)

Version: 1.0
Priority: Critical
Dependencies: Task 1 (Contracts), Task 3 (Frontend Clarification UI)
Owner: AI Agent

---

# Implementation Boundary

This task is a Phase 2 artifact implementation only.

For now, do NOT integrate the clarification module with any API endpoint or
existing planning endpoint. The backend clarification components should be
implemented as independently callable Phase 2 artifacts that can be connected
to orchestration in a later task.

---

# Objective

Implement the backend Clarification Engine that detects critical information gaps
in a transcript before sprint planning begins.

The engine runs as a pre-planning step and produces a `ClarificationArtifact`
that is stored inside `WorkspaceMetadata`.

Planning is never blocked. If gaps exist, questions are surfaced. If no gaps
exist, planning proceeds immediately.

---

# Success Criteria

- Transcript is analyzed for four fields: `timeline`, `tech_stack`, `priorities`, `scope`
- Missing fields are detected deterministically (no LLM)
- Up to 3 clarification questions are selected from static templates
- A `ClarificationArtifact` is produced and stored in `WorkspaceMetadata`
- Planning is never blocked regardless of missing fields
- LLM is used only for transcript analysis, not gap detection or question selection
- Use `utils/logger.py` to proper logging througout the operation.

---

# Scope

## Included

- `TranscriptAnalyzer` — LLM-powered field extraction
- `GapDetector` — deterministic missing field detection
- `QuestionSelector` — deterministic template-based question selection
- `ClarificationArtifactGenerator` — assembles and stores the artifact
- `ClarificationArtifact` model extension to `WorkspaceMetadata`
- Clarification agent entry point at `agents/clarification/`

## Excluded

- Frontend changes
- Conversational answer collection
- Re-analysis after user answers
- Any LLM usage outside `TranscriptAnalyzer`
- New API endpoints (consumed by existing `/generate-plan` orchestration)
- Integration with any existing API endpoint for now
- Planning endpoint changes for now

---

# Architecture Rules

## Rule 1 — Single-Purpose Services

Each component has exactly one responsibility:

```txt
TranscriptAnalyzer   → extract field signals from transcript via LLM
GapDetector          → compare extracted fields against required fields
QuestionSelector     → pick questions from templates based on missing fields
ArtifactGenerator    → assemble ClarificationArtifact and write to metadata
```

No component may perform another component's responsibility.

---

## Rule 2 — LLM Boundary

LLM is permitted only inside `TranscriptAnalyzer`.

`GapDetector` and `QuestionSelector` must be fully deterministic.

---

## Rule 3 — Non-Blocking

The clarification engine must never raise an exception or halt planning
due to missing fields.

If analysis fails, return an empty `TranscriptAnalysis` and proceed.

---

## Rule 4 — Workspace Metadata Storage

The `ClarificationArtifact` is stored inside `WorkspaceMetadata`.

No separate storage system is introduced.

---

# Data Model

## Analyzed Fields

The four required planning fields:

```txt
timeline      — delivery dates, sprint duration, deadlines
tech_stack    — languages, frameworks, platforms
priorities    — feature priority, MVP scope, must-haves
scope         — what is in/out of scope, team size, constraints
```

---

## TranscriptAnalysis

```python
@dataclass
class TranscriptAnalysis:
    timeline: bool        # True if detected in transcript
    tech_stack: bool
    priorities: bool
    scope: bool
```

---

## ClarificationQuestion

```python
@dataclass
class ClarificationQuestion:
    field: str            # "timeline" | "tech_stack" | "priorities" | "scope"
    question: str         # selected from static template
```

---

## ClarificationArtifact

```python
@dataclass
class ClarificationArtifact:
    missing_fields: List[str]
    questions: List[ClarificationQuestion]
    has_gaps: bool
```

---

## WorkspaceMetadata Extension

Extend `models/workspace/metadata.py`:

```python
@dataclass
class WorkspaceMetadata:
    workspace_id: str
    workspace_name: Optional[str] = None
    owner: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    clarification: Optional[ClarificationArtifact] = None   # ← add this
```

---

# File Structure

```txt
agents/
└── clarification/
    ├── __init__.py
    ├── transcript_analyzer.py       # LLM field extraction
    ├── gap_detector.py              # deterministic gap detection
    ├── question_selector.py         # deterministic template selection
    └── artifact_generator.py        # assembles ClarificationArtifact

models/
└── workspace/
    ├── metadata.py                  # extend with clarification field
    └── clarification.py             # new: ClarificationArtifact models
```

---

# Deliverable 1 — ClarificationArtifact Models

Create `models/workspace/clarification.py`.

Contains:

- `TranscriptAnalysis`
- `ClarificationQuestion`
- `ClarificationArtifact`

All as `@dataclass`.

No Pydantic. No validation logic. Data containers only.

---

# Deliverable 2 — TranscriptAnalyzer

File: `agents/clarification/transcript_analyzer.py`

Responsibility: Call the LLM with the transcript and return a `TranscriptAnalysis`.

### Behavior

- Sends transcript to LLM via existing `LLMService`
- Instructs LLM to return a JSON object with four boolean fields
- Parses the JSON response into `TranscriptAnalysis`
- On any failure (LLM error, parse error), returns `TranscriptAnalysis` with all fields `False`

### LLM Prompt Contract

The prompt must instruct the LLM to return exactly:

```json
{
  "timeline": true | false,
  "tech_stack": true | false,
  "priorities": true | false,
  "scope": true | false
}
```

Each field is `true` if sufficient information is present in the transcript, `false` if absent or ambiguous.

### Signature

```python
def analyze(transcript: str) -> TranscriptAnalysis
```

---

# Deliverable 3 — GapDetector

File: `agents/clarification/gap_detector.py`

Responsibility: Compare `TranscriptAnalysis` against the required field set and return a list of missing field names.

### Behavior

- Required fields are the fixed set: `["timeline", "tech_stack", "priorities", "scope"]`
- A field is missing if its value in `TranscriptAnalysis` is `False`
- Returns a plain `List[str]` of missing field names
- No LLM. No external calls. Pure function.

### Signature

```python
def detect_gaps(analysis: TranscriptAnalysis) -> List[str]
```

---

# Deliverable 4 — QuestionSelector

File: `agents/clarification/question_selector.py`

Responsibility: Select up to 3 clarification questions from static templates based on the list of missing fields.

### Question Templates

Defined as a module-level constant. One template per field:

```python
QUESTION_TEMPLATES: dict[str, str] = {
    "timeline":   "What is the expected delivery timeline or sprint duration for this project?",
    "tech_stack": "Which technology stack or frameworks should be used for this project?",
    "priorities": "Which features or deliverables are the highest priority for this sprint?",
    "scope":      "What is in scope for this sprint, and are there any known constraints?",
}
```

### Behavior

- Accepts `missing_fields: List[str]`
- Selects questions only for fields present in `missing_fields`
- Caps output at 3 questions maximum (take first 3 if more than 3 are missing)
- Returns `List[ClarificationQuestion]`
- No LLM. No randomness. Deterministic.

### Signature

```python
def select_questions(missing_fields: List[str]) -> List[ClarificationQuestion]
```

---

# Deliverable 5 — ArtifactGenerator

File: `agents/clarification/artifact_generator.py`

Responsibility: Orchestrate the three services and produce a `ClarificationArtifact`.

### Behavior

1. Call `TranscriptAnalyzer.analyze(transcript)` → `TranscriptAnalysis`
2. Call `GapDetector.detect_gaps(analysis)` → `List[str]`
3. Call `QuestionSelector.select_questions(missing_fields)` → `List[ClarificationQuestion]`
4. Assemble and return `ClarificationArtifact`

### Signature

```python
def generate(transcript: str) -> ClarificationArtifact
```

### Output Contract

```python
ClarificationArtifact(
    missing_fields=["timeline", "tech_stack"],   # example
    questions=[ClarificationQuestion(...)],       # up to 3
    has_gaps=True                                 # True if missing_fields is non-empty
)
```

---

# Deliverable 6 — WorkspaceMetadata Extension

Modify `models/workspace/metadata.py`.

Add optional `clarification` field of type `Optional[ClarificationArtifact]`.

Default: `None`.

No other changes to the model.

---

# Deliverable 7 — Clarification Agent Entry Point

File: `agents/clarification/__init__.py`

Export `generate` from `artifact_generator` as the public interface:

```python
from .artifact_generator import generate as run_clarification
```

In a later orchestration task, the orchestration layer will call
`run_clarification(transcript)` and write the result to
`workspace.metadata.clarification`.

---

# Future Integration Point

The clarification engine is intended to be called by the planning orchestrator
before `PlannerAgent` in a later integration task.

Do not implement this integration as part of Task 4.

Future orchestration sequence:

```txt
1. Receive transcript
2. run_clarification(transcript) → ClarificationArtifact
3. workspace.metadata.clarification = artifact
4. PlannerAgent runs (regardless of has_gaps)
5. AssignerAgent runs
6. Evaluation runs
7. WorkspaceState returned
```

The orchestrator must not gate planning on `has_gaps`.

---

# Output Contract

The `ClarificationArtifact` stored in `WorkspaceMetadata` must always contain:

```json
{
  "missing_fields": ["timeline", "scope"],
  "questions": [
    {
      "field": "timeline",
      "question": "What is the expected delivery timeline or sprint duration for this project?"
    },
    {
      "field": "scope",
      "question": "What is in scope for this sprint, and are there any known constraints?"
    }
  ],
  "has_gaps": true
}
```

If no gaps are detected:

```json
{
  "missing_fields": [],
  "questions": [],
  "has_gaps": false
}
```

---

# Error Handling

| Failure Point | Behavior |
|---|---|
| LLM call fails | `TranscriptAnalysis` all fields `False`, planning continues |
| LLM returns malformed JSON | Same as above |
| `missing_fields` is empty | `ClarificationArtifact` with `has_gaps=False`, no questions |
| More than 4 fields missing | Impossible by design (only 4 fields exist) |

No exception should propagate out of `ArtifactGenerator.generate()`.

---

# Constraints

- Maximum 3 questions returned
- Questions come only from `QUESTION_TEMPLATES` — no LLM-generated questions
- `GapDetector` and `QuestionSelector` contain zero LLM calls
- `ClarificationArtifact` is stored in `WorkspaceMetadata`, not a separate store
- Planning is never blocked

---

# Acceptance Criteria

Task 4 is complete when:

- [ ] `models/workspace/clarification.py` exists with all three dataclasses
- [ ] `WorkspaceMetadata` has an optional `clarification` field
- [ ] `TranscriptAnalyzer.analyze()` calls LLM and returns `TranscriptAnalysis`
- [ ] `TranscriptAnalyzer` returns all-`False` analysis on any failure
- [ ] `GapDetector.detect_gaps()` returns correct missing fields deterministically
- [ ] `QuestionSelector.select_questions()` returns at most 3 questions from templates
- [ ] `ArtifactGenerator.generate()` assembles `ClarificationArtifact` correctly
- [ ] `run_clarification` is exported from `agents/clarification/__init__.py`
- [ ] Clarification artifacts remain independently callable without endpoint integration
- [ ] No LLM calls exist outside `TranscriptAnalyzer`
- [ ] No exception propagates from the clarification engine

---

# Non-Goals

Do NOT implement:

- Answer collection or re-analysis after user responds
- Conversational clarification loop
- Clarification-gated planning (planning always runs)
- New API endpoints for clarification
- Integration with existing planning endpoints
- Frontend changes
- Scoring or weighting of missing fields
- Dynamic question generation via LLM
