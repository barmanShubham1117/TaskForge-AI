# Feature Specification
# TaskForge AI — Phase 2
# Task 1: Architecture Foundation & Contract Definition

Version: 1.0
Priority: Critical
Dependencies: Existing Phase-1 Backend
Owner: AI Agent

---

# Objective

Establish the foundational contracts and architecture required for all future Phase-2 development.

At the end:

- WorkspaceState is finalized
- API contracts are finalized
- SSE contracts are finalized
- Frontend types are generated
- Mock data is available
- Backend contract models exist
- No business logic implementation yet
- No UI implementation yet
- No workflow implementation yet

This is strictly about creating the foundation that all future features depend on.

---

# Success Criteria

The system should provide:

- Single source of truth WorkspaceState
- Strongly typed contracts
- Backend request/response models
- Frontend TypeScript models
- Mock workspace data
- SSE event definitions
- API specification documentation

Future implementation should be able to build entirely on top of these contracts without modifying them.

---

# Scope

## Included

### Backend

- WorkspaceState models
- API request models
- API response models
- SSE event models
- Shared enums
- Mock generators

### Frontend

- Type definitions
- API client interfaces
- SSE event interfaces

### Documentation

- API contract specification
- WorkspaceState specification
- SSE specification

---

## Excluded

### Backend Logic

Do NOT implement:

- PlannerAgent
- AssignerAgent
- Retrieval
- Evaluation
- Validation
- Repair

### Frontend

Do NOT implement:

- Pages
- Components
- Layouts
- Styling

### Integrations

Do NOT implement:

- Trello
- Chroma
- Ollama
- Groq

---

# Architecture Rules

## Rule 1

WorkspaceState is the only source of truth.

Every feature in Phase 2 must operate on WorkspaceState.

---

## Rule 2

All API endpoints return or modify WorkspaceState.

---

## Rule 3

Frontend should never construct business state.

Frontend only renders WorkspaceState.

---

## Rule 4

SSE events are informational only.

WorkspaceState remains authoritative.

---

# Deliverable 1
# WorkspaceState Contract

Create:

```txt
models/workspace/
```

Structure:

```txt
models/
└── workspace/
    ├── workspace_state.py
    ├── sprint.py
    ├── task.py
    ├── evaluation.py
    ├── warning.py
    ├── reasoning.py
    ├── operation.py
    ├── metadata.py
    └── repair_action.py
```

---

## WorkspaceState

```python
class WorkspaceState:
    workspace_id: str

    plan: SprintPlan

    evaluation: EvaluationSummary

    warnings: List[Warning]

    reasoning: List[ReasoningEvent]

    operations_history: List[Operation]

    metadata: WorkspaceMetadata

    repair_actions: List[RepairAction]
```

---

# Deliverable 2
# Sprint Models

## SprintPlan

```python
class SprintPlan:
    project_name: str
    sprints: List[Sprint]
```

---

## Sprint

```python
class Sprint:
    sprint_id: str

    title: str

    goal: str

    start_date: str

    end_date: str

    tasks: List[Task]
```

---

## Task

```python
class Task:
    task_id: str

    title: str

    description: str

    assignee: str

    priority: str

    story_points: int

    dependencies: List[str]

    reasoning_summary: str

    confidence_score: float
```

---

# Deliverable 3
# Evaluation Models

Create:

```txt
models/evaluation/
```

Metrics:

```python
class EvaluationSummary:
    context_relevance: float

    assignment_confidence: float

    retrieval_precision: float

    sprint_balance: float

    workload_distribution: float
```

Range:

```txt
0.0 → 1.0
```

---

# Deliverable 4
# Warning Models

```python
class Warning:
    warning_id: str

    code: str

    severity: str

    message: str

    affected_entities: List[str]
```

---

## Supported Severities

```txt
INFO
WARNING
CRITICAL
```

---

# Deliverable 5
# Reasoning Event Models

Reasoning visibility must never expose chain-of-thought.

Create:

```python
class ReasoningEvent:
    timestamp: str

    event_type: str

    title: str

    summary: str
```

---

## Allowed Event Types

```txt
ANALYSIS

PLANNING

RETRIEVAL

ASSIGNMENT

EVALUATION

VALIDATION

EXPORT
```

---

# Deliverable 6
# Operations Contract

Supported operations:

```txt
MOVE_TASK

CHANGE_ASSIGNEE

SPLIT_TASK

CHANGE_PRIORITY

REGENERATE_SPRINT
```

---

## Operation Model

```python
class Operation:
    operation_id: str

    operation_type: str

    payload: dict

    timestamp: str
```

---

# Deliverable 7
# Repair Action Model

```python
class RepairAction:
    repair_id: str

    action_type: str

    reason: str

    affected_entities: List[str]
```

---

# Deliverable 8
# API Contracts

Create:

```txt
models/api/
```

---

## POST /generate-plan

### Request

```json
{
  "transcript": "string"
}
```

### Response

```json
{
  "workspace": {}
}
```

---

## GET /workspace/{id}

### Response

```json
{
  "workspace": {}
}
```

---

## POST /operations

### Request

```json
{
  "workspace_id": "string",
  "operation": {}
}
```

### Response

```json
{
  "workspace": {}
}
```

---

## POST /export/trello

### Request

```json
{
  "workspace_id": "string",
  "api_key": "string",
  "token": "string"
}
```

### Response

```json
{
  "export_id": "string"
}
```

---

# Deliverable 9
# SSE Contract

Create:

```txt
models/streaming/
```

---

## Event Schema

```json
{
  "event": "string",
  "timestamp": "string",
  "payload": {}
}
```

---

## Supported Events

```txt
workflow.started

clarification.generated

planning.started

planning.completed

assignment.started

assignment.completed

evaluation.completed

repair.triggered

workspace.updated

export.started

export.completed
```

---

# Deliverable 10
# Frontend Types

Location:

```txt
ui/react-app/src/types/
```

Generate TypeScript equivalents for:

```txt
WorkspaceState

SprintPlan

Sprint

Task

EvaluationSummary

Warning

ReasoningEvent

Operation

RepairAction
```

---

# Deliverable 11
# API Client Contracts

Create:

```txt
ui/react-app/src/services/
```

Files:

```txt
workspaceApi.ts

operationsApi.ts

exportApi.ts

sseClient.ts
```

Only interface definitions.

No implementation.

---

# Deliverable 12
# Mock Data

Create:

```txt
ui/react-app/src/mocks/
```

Files:

```txt
workspace.mock.json

evaluation.mock.json

reasoning.mock.json

warnings.mock.json
```

Requirements:

- Realistic data
- 2 sprints
- 10+ tasks
- 3 employees
- Multiple warnings
- Evaluation scores populated

---

# Deliverable 13
# OpenAPI Specification

Create:

```txt
docs/api-contracts.md
```

Document:

- Endpoints
- Request schemas
- Response schemas
- SSE events
- Error formats

---

# Acceptance Criteria

It is complete when:

- WorkspaceState is fully defined
- All backend models compile
- All frontend types compile
- Mock data validates against types
- API contracts are documented
- SSE contracts are documented
- No TODO placeholders exist
- No business logic has been implemented

---

# Non-Goals

Do NOT implement:

- React pages
- React layouts
- React components
- Planner workflows
- Retrieval
- Assignment
- Evaluation logic
- Validation logic
- Trello export logic
- Streaming implementation

Only create the architecture and contracts required for future tasks.