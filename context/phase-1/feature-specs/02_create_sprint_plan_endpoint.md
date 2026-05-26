# Feature Spec: Sprint Plan API Endpoints

## Pre-Implementation Checklist

Read the following files before starting:
- `AGENTS.md` → lists all context files to read first
- `context/phase-1/project-overview.md`
- `context/phase-1/architecture.md`
- `context/phase-1/code-standards.md`
- `context/phase-1/ai-workflow-rules.md`
- `context/phase-1/progress-tracker.md`

---

## Goal

Implement the FastAPI backend with two endpoints:
1. `GET /api/health` — health check
2. `POST /api/plan-sprint` — accepts a transcript and returns a structured sprint plan

The API layer is the **only** orchestration point. No business logic lives in the UI.

---

## Files to Modify

| File | Action |
|------|--------|
| `app/config.py` | Add app-level configuration (app name, version, description) |
| `app/main.py` | Replace placeholder with full FastAPI app and both endpoints |

## Files to Read (Do NOT Modify)

| File | Why |
|------|-----|
| `agents/planner_agent.py` | Understand `PlannerAgent` interface — use `create_planner_agent()` factory and call `.plan_from_transcript(transcript)` |
| `models/sprint_model.py` | Understand the return shape of `plan_from_transcript()` |
| `logger.py` | Use `get_logger(__name__)` — do not instantiate `DailyLogger` directly |

---

## `app/config.py`

Define a `Settings` class using `pydantic_settings.BaseSettings` (or a plain dataclass if pydantic-settings is not installed — check existing imports in the project first).

Fields to include:

```
app_name: str = "TaskForge AI"
app_version: str = "0.1.0"
app_description: str = "AI-powered sprint planning API"
```

Expose a single `settings` instance at module level so `main.py` can import it directly:

```python
settings = Settings()
```

---

## `app/main.py`

### Imports

```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator
from app.config import settings
from agents.planner_agent import create_planner_agent
from logger import get_logger
```

> The `sys.path` insert is required because `agents/`, `logger.py`, and `models/` live at the project root, not inside `app/`.

### App Instantiation

```python
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=settings.app_description,
)
logger = get_logger(__name__)
```

---

## Endpoint 1: `GET /api/health`

### Route

```
GET /api/health
```

### Behaviour

- Returns HTTP 200 with a fixed JSON body.
- No inputs, no external calls, no agent usage.
- Log one `INFO` line on each call.

### Response Body (exact shape)

```json
{
  "status": "ok"
}
```

### Log

```
INFO: Health check requested.
```

---

## Endpoint 2: `POST /api/plan-sprint`

### Route

```
POST /api/plan-sprint
Content-Type: application/json
```

### Request Body

Define a Pydantic model `SprintPlanRequest`:

```python
class SprintPlanRequest(BaseModel):
    transcript: str

    @field_validator("transcript")
    @classmethod
    def transcript_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("transcript must not be empty")
        return v.strip()
```

Validation rules (enforced at the Pydantic level, before the agent is called):
- `transcript` is required — missing field → HTTP 422 (FastAPI default)
- `transcript` after stripping must not be empty → HTTP 422

> Do NOT add a minimum length check here. `PlannerAgent._validate_transcript()` already warns when the transcript is under 50 characters. Avoid duplicating that logic.

### Handler Logic (step by step)

1. Log `INFO`: `"Received /api/plan-sprint request."`
2. Instantiate the agent: `agent = create_planner_agent()`
3. Call: `result = agent.plan_from_transcript(request.transcript)`
   - `plan_from_transcript` returns a `dict` with keys:
     - `"plan"` → `dict` matching `SprintPlan.to_dict()` shape (`sprints: list`, `notes: str`)
     - `"total_elapsed_seconds"` → `float`
4. Log `INFO`: `"Sprint plan generated successfully."`
5. Return the `result` dict directly as the JSON response.

### Error Handling

Wrap the agent call in a `try/except`:

| Exception type | HTTP status | Response body | Log level |
|----------------|-------------|---------------|-----------|
| `ValueError` | 422 | `{"detail": "<exception message>"}` | `WARNING` |
| Any other `Exception` | 500 | `{"detail": "Internal server error."}` | `ERROR` (log full exception with `exc_info=True`) |

Use `raise HTTPException(status_code=..., detail=...)` for both cases.

### Success Response Body (exact shape)

```json
{
  "plan": {
    "sprints": [ ... ],
    "notes": "..."
  },
  "total_elapsed_seconds": 4.217
}
```

This is the direct return value of `agent.plan_from_transcript()` — do not reshape or wrap it.

---

## Logging Summary

| Location | Level | Message |
|----------|-------|---------|
| `GET /api/health` handler | INFO | `"Health check requested."` |
| `POST /api/plan-sprint` — on entry | INFO | `"Received /api/plan-sprint request."` |
| `POST /api/plan-sprint` — on success | INFO | `"Sprint plan generated successfully."` |
| `POST /api/plan-sprint` — on `ValueError` | WARNING | The exception message string |
| `POST /api/plan-sprint` — on unexpected error | ERROR | `"Unexpected error during sprint planning."` with `exc_info=True` |

All logs go through `get_logger(__name__)` from `logger.py`. Do not use `print()`.

---

## What NOT to Do

- Do NOT modify `agents/planner_agent.py`
- Do NOT modify `models/sprint_model.py`
- Do NOT add authentication, CORS, or middleware (out of scope for this feature)
- Do NOT add a minimum transcript length validation in `main.py` — the agent handles that
- Do NOT call `LLMService` or any model directly from `main.py` — only go through `PlannerAgent`
- Do NOT add any other endpoints beyond the two specified

---

## Completion Criteria

- [ ] `GET /api/health` returns `{"status": "ok"}` with HTTP 200
- [ ] `POST /api/plan-sprint` with a valid transcript returns the sprint plan JSON
- [ ] `POST /api/plan-sprint` with an empty transcript returns HTTP 422
- [ ] `POST /api/plan-sprint` with a missing `transcript` field returns HTTP 422
- [ ] All log lines appear in `logs/TaskForgeAI <date>.log`
- [ ] `app/config.py` exports a `settings` instance
- [ ] `progress-tracker.md` is updated after implementation
