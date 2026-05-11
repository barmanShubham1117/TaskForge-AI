# Feature Spec: Backend API Endpoints

## Overview

Rewrite `app/main.py` to expose a clean, well-structured FastAPI application with two groups of endpoints:

1. **Employee CRUD** — single and bulk operations for managing employee data in the vector database via `rag/ingest.py` (`IngestionPipeline`) and `services/db_service.py` (`DBService`).
2. **Sprint Planner** — validates a meeting transcript, confirms employee data exists, then orchestrates `PlannerAgent` → `AssignerAgent` to produce a fully assigned sprint plan.

**Pre-requisite:** Read `AGENTS.md` before starting.

---

## Requirements

### Core Requirements
- All routes follow a consistent `/api/<resource>/<action>` URL pattern
- Every response uses a uniform JSON envelope (see [Response Envelope](#response-envelope))
- Input is validated via Pydantic request models before any processing begins
- Errors are caught at the route level and mapped to appropriate HTTP status codes
- All operations are logged using `logger.py` at appropriate levels
- Employee data must exist in the vector DB before the sprint planner will run

---

## Response Envelope

Every endpoint returns the same top-level shape:

```json
{
  "success": true,
  "data": { ... },
  "error": null
}
```

On failure:

```json
{
  "success": false,
  "data": null,
  "error": "Human-readable error message"
}
```

Define a helper `_ok(data)` and `_err(message)` in `main.py` to build these dicts — never construct them inline inside route handlers.

---

## Request Models (Pydantic)

Define all request models at the top of `main.py`, after imports.

### `AddEmployeeRequest`
| Field | Type | Validation |
|---|---|---|
| `employee` | `Dict[str, Any]` | Must be a non-empty dict |

### `AddEmployeesRequest`
| Field | Type | Validation |
|---|---|---|
| `employees` | `List[Dict[str, Any]]` | Must be a non-empty list |

### `UpdateEmployeeRequest`
| Field | Type | Validation |
|---|---|---|
| `employee` | `Dict[str, Any]` | Must be a non-empty dict |

### `SprintPlanRequest`
| Field | Type | Validation |
|---|---|---|
| `transcript` | `str` | Must not be empty or whitespace-only |

Use `@field_validator` for all custom validation. Raise `ValueError` with a descriptive message on failure.

---

## Endpoints

### Health Check

#### `GET /api/health`
- **Purpose**: Confirm the API is running
- **Process**: Log the request, return status
- **Response `data`**:
  ```json
  { "status": "ok" }
  ```

---

### Employee Endpoints

All employee endpoints use `IngestionPipeline` (from `rag/ingest.py`) and `DBService` (from `services/db_service.py`). Instantiate both once per request inside the route handler — do not use module-level singletons.

#### `POST /api/employees`
- **Purpose**: Add a single employee to the vector database
- **Request body**: `AddEmployeeRequest`
- **Process**:
  - Validate the employee dict using `IngestionPipeline.validate_employee()`
  - If invalid → return `400` with the validation error message
  - Call `IngestionPipeline.ingest_employee()`
  - If ingestion fails → return `500`
  - Log success with employee ID
- **Response `data`**:
  ```json
  { "id": "emp_01", "message": "Employee added successfully" }
  ```
- **Error codes**: `400` (validation), `500` (ingestion failure)

#### `POST /api/employees/bulk`
- **Purpose**: Add multiple employees in a single request
- **Request body**: `AddEmployeesRequest`
- **Process**:
  - Call `IngestionPipeline.validate_employees()` to pre-validate the batch
  - If all records are invalid → return `400` with the errors list
  - Call `IngestionPipeline.ingest_employees()` with the valid records only
  - Log total, successful, and failed counts
- **Response `data`**:
  ```json
  {
    "total": 5,
    "successful": 4,
    "failed": 1,
    "failed_ids": ["emp_03"],
    "errors": ["Employee at index 2: 'experience' must be an integer between 0 and 50"]
  }
  ```
- **Error codes**: `400` (all records invalid), `500` (unexpected failure)

#### `GET /api/employees`
- **Purpose**: Retrieve all employees from the vector database
- **Process**:
  - Call `DBService.get_all_documents("employees")`
  - Return the list of employee records
  - Log the count retrieved
- **Response `data`**:
  ```json
  {
    "employees": [ { "id": "emp_01", "document": "...", "metadata": { ... } } ],
    "total": 1
  }
  ```
- **Error codes**: `500` (retrieval failure)

#### `GET /api/employees/{employee_id}`
- **Purpose**: Retrieve a single employee by ID
- **Process**:
  - Call `DBService.get_all_documents("employees")` and filter by `id`
  - If not found → return `404`
  - Log the lookup
- **Response `data`**:
  ```json
  { "id": "emp_01", "document": "...", "metadata": { ... } }
  ```
- **Error codes**: `404` (not found), `500` (retrieval failure)

#### `PUT /api/employees/{employee_id}`
- **Purpose**: Update an existing employee's data
- **Request body**: `UpdateEmployeeRequest`
- **Process**:
  - Validate the employee dict using `IngestionPipeline.validate_employee()`
  - If invalid → return `400`
  - Re-generate the employee text and embedding via `IngestionPipeline._create_employee_text()` and `EmbeddingService.embed()`
  - Call `DBService.update_document("employees", employee_id, document=text, embedding=embedding, metadata=metadata)`
  - If `ValueError` is raised (not found) → return `404`
  - Log the update with employee ID
- **Response `data`**:
  ```json
  { "id": "emp_01", "message": "Employee updated successfully" }
  ```
- **Error codes**: `400` (validation), `404` (not found), `500` (update failure)

#### `DELETE /api/employees/{employee_id}`
- **Purpose**: Remove an employee from the vector database
- **Process**:
  - Call `DBService.delete_document("employees", employee_id)`
  - Log the deletion
- **Response `data`**:
  ```json
  { "id": "emp_01", "message": "Employee deleted successfully" }
  ```
- **Error codes**: `404` (not found), `500` (deletion failure)

---

### Sprint Planner Endpoint

#### `POST /api/plan-sprint`
- **Purpose**: Generate a fully assigned sprint plan from a meeting transcript
- **Request body**: `SprintPlanRequest`
- **Process**:
  1. **Guard — employee data check**: Call `DBService.get_all_documents("employees")`. If the result is empty, return `400` with message `"No employee data found. Please add employees before running the sprint planner."`
  2. **Plan**: Instantiate `PlannerAgent`, call `plan_from_transcript(transcript)`. On `ValueError` → return `422`. On any other exception → return `500`.
  3. **Assign**: Instantiate `AssignerAgent`, call `assign_sprint_plan(plan_output["plan"])`. On failure → return `500`.
  4. Log total elapsed time across both agents
- **Response `data`**:
  ```json
  {
    "plan": { ... },
    "total_elapsed_seconds": 7.42
  }
  ```
- **Error codes**: `400` (no employees), `422` (invalid transcript), `500` (agent failure)

---

## Error Handling Strategy

| Scenario | HTTP Code | Log Level |
|---|---|---|
| Pydantic validation failure | `422` (auto by FastAPI) | — |
| Business validation failure (empty transcript, invalid employee) | `400` | WARNING |
| Resource not found | `404` | WARNING |
| Agent / ingestion / DB failure | `500` | ERROR |
| Unexpected exception | `500` | ERROR |

- Never expose raw exception messages to the client for `500` errors — use a generic `"Internal server error."` message and log the full traceback with `exc_info=True`.
- For `400` and `404`, the validation/not-found message is safe to surface directly.

---

## Logging Strategy

- **INFO**: Every request received (log endpoint + key identifiers), every successful operation with counts or IDs
- **WARNING**: Validation failures, not-found lookups, no employee data guard triggered
- **ERROR**: Any exception that results in a `500` response, always with `exc_info=True`

---

## Integration Points

1. **Ingestion Pipeline** (`rag/ingest.py`):
   - `validate_employee()`, `validate_employees()` — pre-validation before ingestion
   - `ingest_employee()`, `ingest_employees()` — write to vector DB
   - `_create_employee_text()` — used during update to regenerate the document text

2. **DB Service** (`services/db_service.py`):
   - `get_all_documents("employees")` — read all employees, used for GET and the sprint planner guard
   - `update_document()` — used for PUT
   - `delete_document()` — used for DELETE

3. **Embedding Service** (`services/embedding_service.py`):
   - `embed(text)` — regenerate embedding during employee update

4. **Planner Agent** (`agents/planner_agent.py`):
   - `PlannerAgent.plan_from_transcript(transcript)` — step 1 of sprint planning

5. **Assigner Agent** (`agents/assigner_agent.py`):
   - `AssignerAgent.assign_sprint_plan(plan)` — step 2 of sprint planning

6. **Logger** (`logger.py`):
   - `get_logger(__name__)` — module-level logger instance

---

## File Structure

Only `app/main.py` is modified. No new files are created.

```
app/
└── main.py   ← rewrite this file
```

---

## Example Usage

### Add a single employee
```http
POST /api/employees
Content-Type: application/json

{
  "employee": {
    "id": "emp_01",
    "name": "Alice",
    "email": "alice@example.com",
    "role": "Backend Developer",
    "skills": ["Python", "FastAPI"],
    "experience": 4,
    "availability": "High"
  }
}
```

Response:
```json
{
  "success": true,
  "data": { "id": "emp_01", "message": "Employee added successfully" },
  "error": null
}
```

### Run sprint planner with no employees loaded
```http
POST /api/plan-sprint
Content-Type: application/json

{ "transcript": "We need to build a login page..." }
```

Response:
```json
{
  "success": false,
  "data": null,
  "error": "No employee data found. Please add employees before running the sprint planner."
}
```

### Run sprint planner successfully
```http
POST /api/plan-sprint
Content-Type: application/json

{ "transcript": "We need to migrate auth to Clerk and integrate Razorpay..." }
```

Response:
```json
{
  "success": true,
  "data": {
    "plan": {
      "sprints": [ { "sprint_name": "Sprint 1", "tasks": [ { "id": "T-001", "assignee": "Alice", ... } ] } ],
      "notes": ""
    },
    "total_elapsed_seconds": 7.42
  },
  "error": null
}
```

---

## Testing Considerations

- **Employee CRUD**:
  - `POST /api/employees` with valid data → `200`, employee stored
  - `POST /api/employees` with missing required field → `400`
  - `POST /api/employees/bulk` with mixed valid/invalid → partial success response
  - `GET /api/employees` → returns all stored employees
  - `GET /api/employees/{id}` with unknown ID → `404`
  - `PUT /api/employees/{id}` with valid update → `200`
  - `DELETE /api/employees/{id}` → `200`, employee removed

- **Sprint Planner**:
  - `POST /api/plan-sprint` with no employees in DB → `400` guard triggered
  - `POST /api/plan-sprint` with empty transcript → `422`
  - `POST /api/plan-sprint` with valid transcript and employees → `200` with assigned plan

- **Logging**:
  - INFO logged at start and completion of every request
  - WARNING logged for validation failures and not-found cases
  - ERROR logged with `exc_info=True` for all `500` responses
