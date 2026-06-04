# Feature Specification
# TaskForge AI — Phase 2
# Task 6: Retriever Layer

Version: 1.0
Priority: Critical
Dependencies: Task 5 (Planner Agent Backend)
Owner: AI Agent

---

# Implementation Boundary

This task implements the Phase 2 Retriever Layer responsible for taking generated tasks from the Planner Agent and returning ranked employee candidates for each task.

This is a backend-only implementation. Do not integrate assignment logic, evaluation scoring, workspace state mutations, or orchestration wiring in this task.

---

# Objective

Build a self-contained retrieval pipeline that accepts a list of `TaskPlan` objects and returns per-task candidate results using the existing ChromaDB `employees` collection and `EmbeddingService`.

Each result must conform to:

```json
{
  "task_id": "",
  "candidates": []
}
```

---

# Success Criteria

- Each task produces a structured retrieval result with `task_id` and `candidates`
- Queries are built deterministically from task fields
- Retrieval uses the existing `employees` Chroma collection without modification
- Metadata filtering is applied when availability data is present
- Skill overlap scoring is computed deterministically without an external reranking model
- Top-k is configurable per call
- Retrieval metadata is attached to every result
- No forbidden retrieval strategies are used
- All components are independently testable
- Proper logging system, using `utils/logger.py`

---

# Scope

## Included

- Task Query Builder
- Chroma Retrieval Service (wrapping existing `RetrievalPipeline`)
- Candidate Ranking (deterministic skill overlap scoring)
- Retrieval Result Formatter
- Retrieval models
- Unit tests
- Logging system

## Excluded

- Employee assignment logic
- LLM calls of any kind
- Evaluation or confidence scoring beyond retrieval metadata
- Workspace state mutations
- API endpoint wiring
- Frontend changes
- Graph RAG, hybrid search, external search, memory graphs, reranking models

---

# Architecture Rules

## Rule 1 — Reuse Existing Infrastructure

The retrieval layer must reuse:

- `RetrievalPipeline` from `rag/retriever.py` for Chroma queries
- `EmbeddingService` from `services/embedding_service.py` for query embedding
- `DBService` from `services/db_service.py` for collection access
- The existing `employees` Chroma collection

Do not create new Chroma collections or new embedding models.

## Rule 2 — No LLM Calls

The retriever layer is fully deterministic. No LLM invocations are permitted at any stage.

## Rule 3 — Single Responsibility Per Component

- Query Builder: constructs query strings from task fields only
- Chroma Retrieval Service: executes semantic search and metadata filtering
- Candidate Ranker: applies deterministic skill overlap scoring
- Result Formatter: assembles the final output contract

## Rule 4 — Forbidden Strategies

Do not implement:

- Graph RAG
- Hybrid search (BM25 + vector)
- External search APIs
- Memory graphs
- Neural reranking models (cross-encoders, etc.)

## Rule 5 — Configurable Top-K

`top_k` must be a parameter at the retrieval service level with a sensible default. It must not be hardcoded inside individual components.

---

# Data Models

## Input

The retriever accepts a list of `TaskPlan` objects from `models/sprint_model.py`:

```python
@dataclass
class TaskPlan:
    id: str
    epic_id: str
    title: str
    description: str
    priority: str
    dependencies: List[str]
    story_points: int
    sprint_id: str
```

No new input model is required. Consume `TaskPlan` directly.

---

## Output Models

Create in `models/retrieval.py`:

```python
@dataclass
class RetrievalCandidate:
    employee_id: str
    name: str
    role: str
    skills: List[str]
    availability: str
    experience: int
    semantic_score: float       # 1.0 - chroma distance
    skill_overlap_score: float  # deterministic overlap ratio
    combined_score: float       # weighted combination
    metadata: Dict[str, Any]

@dataclass
class TaskRetrievalResult:
    task_id: str
    query_used: str
    candidates: List[RetrievalCandidate]
    retrieval_metadata: RetrievalMetadata

@dataclass
class RetrievalMetadata:
    top_k_requested: int
    top_k_returned: int
    filters_applied: Dict[str, Any]
    collection_name: str

@dataclass
class RetrievalBatchResult:
    results: List[TaskRetrievalResult]
    total_tasks: int
    successful_retrievals: int
    failed_task_ids: List[str]
```

### Field rules

- `semantic_score`: `1.0 - chroma_distance`, range `[0.0, 1.0]`
- `skill_overlap_score`: ratio of matched skills to total required skills, range `[0.0, 1.0]`
- `combined_score`: `(0.6 * semantic_score) + (0.4 * skill_overlap_score)`
- `candidates` are sorted by `combined_score` descending
- `retrieval_metadata` is always populated, even on empty results

---

# Component Specifications

## 1. Task Query Builder

File: `rag/retrieval/query_builder.py`

Responsibility: Build a retrieval query string from a `TaskPlan`.

### Query construction rules

Concatenate non-empty values in this order:

1. `task.title`
2. `task.description`
3. `task.epic_id` (treated as a domain hint)

Strip and join with a single space. Return the resulting string.

If all fields are empty after stripping, raise `ValueError("Cannot build query from empty task fields")`.

### Skill extraction

Extract candidate skill terms from the query string for use by the ranker. Return them as a lowercase list of individual tokens after splitting on whitespace and punctuation.

### Interface

```python
class TaskQueryBuilder:
    def build_query(self, task: TaskPlan) -> str: ...
    def extract_skill_terms(self, task: TaskPlan) -> List[str]: ...
```

---

## 2. Chroma Retrieval Service

File: `rag/retrieval/chroma_retrieval_service.py`

Responsibility: Execute semantic search against the `employees` collection using the existing `RetrievalPipeline`. Apply metadata filters when provided.

### Behavior

- Delegate all Chroma queries to `RetrievalPipeline.retrieve_employees()`
- Pass `filters` as a Chroma `where` clause when availability filtering is requested
- Return raw retrieval results as returned by `RetrievalPipeline`
- Do not re-embed or re-score at this layer

### Availability filter

When `availability_filter` is provided (e.g. `"High"`), pass:

```python
filters = {"availability": availability_filter}
```

to `retrieve_employees()`. Otherwise pass `None`.

### Interface

```python
class ChromaRetrievalService:
    def __init__(self) -> None: ...  # instantiates RetrievalPipeline internally

    def retrieve_for_query(
        self,
        query: str,
        top_k: int = 5,
        availability_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]: ...
```

---

## 3. Candidate Ranker

File: `rag/ranking/candidate_ranker.py`

Responsibility: Apply deterministic skill overlap scoring and compute `combined_score`. Sort candidates by `combined_score` descending.

### Skill overlap scoring

```
skill_overlap_score = matched_skills / max(len(task_skill_terms), 1)
```

Where `matched_skills` is the count of `task_skill_terms` that appear as substrings (case-insensitive) in the candidate's skills list joined as a single string.

### Combined score

```
combined_score = (0.6 * semantic_score) + (0.4 * skill_overlap_score)
```

### Candidate construction

For each raw Chroma result, construct a `RetrievalCandidate`:

- `employee_id`: `result["id"]`
- `name`: `result["metadata"]["name"]`
- `role`: `result["metadata"]["role"]`
- `skills`: `result["metadata"].get("skills", [])` — parse from string if stored as comma-separated
- `availability`: `result["metadata"]["availability"]`
- `experience`: `result["metadata"]["experience"]`
- `semantic_score`: `1.0 - result["distance"]`
- `skill_overlap_score`: computed as above
- `combined_score`: computed as above
- `metadata`: full `result["metadata"]` dict

### Interface

```python
class CandidateRanker:
    def rank(
        self,
        raw_results: List[Dict[str, Any]],
        task_skill_terms: List[str],
    ) -> List[RetrievalCandidate]: ...
```

---

## 4. Retrieval Result Formatter

File: `rag/retrieval/result_formatter.py`

Responsibility: Assemble `TaskRetrievalResult` from ranked candidates and retrieval metadata.

### Behavior

- Populate `task_id`, `query_used`, `candidates`, and `retrieval_metadata`
- `retrieval_metadata.top_k_returned` reflects the actual count of candidates returned
- `retrieval_metadata.filters_applied` records the filter dict used (empty dict if none)
- Always return a valid `TaskRetrievalResult`, even when `candidates` is empty

### Interface

```python
class RetrievalResultFormatter:
    def format(
        self,
        task_id: str,
        query_used: str,
        ranked_candidates: List[RetrievalCandidate],
        top_k_requested: int,
        filters_applied: Dict[str, Any],
        collection_name: str = "employees",
    ) -> TaskRetrievalResult: ...
```

---

## 5. Retrieval Pipeline Orchestrator

File: `rag/retrieval/retrieval_pipeline.py`

Responsibility: Coordinate all four components for a batch of tasks. This is the single public entry point for the retriever layer.

### Behavior

- Accept a list of `TaskPlan` objects and a `top_k` parameter
- For each task: build query → retrieve → rank → format
- Catch per-task exceptions without failing the entire batch
- Record failed task IDs in `RetrievalBatchResult.failed_task_ids`
- Log each stage at appropriate levels

### Interface

```python
class TaskRetrieverPipeline:
    def __init__(self) -> None: ...  # instantiates all four components internally

    def retrieve_for_tasks(
        self,
        tasks: List[TaskPlan],
        top_k: int = 5,
        availability_filter: Optional[str] = None,
    ) -> RetrievalBatchResult: ...
```

---

# Folder Structure

```
rag/
├── retrieval/
│   ├── __init__.py
│   ├── query_builder.py
│   ├── chroma_retrieval_service.py
│   ├── result_formatter.py
│   └── retrieval_pipeline.py
├── ranking/
│   ├── __init__.py
│   └── candidate_ranker.py
├── __init__.py
├── ingest.py          # existing — do not modify
└── retriever.py       # existing — do not modify

models/
├── retrieval.py       # new — retrieval output models
└── ...                # existing — do not modify
```

The existing `rag/retriever.py` and `rag/ingest.py` are not modified. The new `rag/retrieval/` and `rag/ranking/` subdirectories extend the existing structure incrementally.

---

# Service Structure

## Dependency graph

```
TaskRetrieverPipeline
  ├── TaskQueryBuilder
  ├── ChromaRetrievalService
  │     └── RetrievalPipeline (existing)
  │           ├── EmbeddingService (existing)
  │           └── DBService (existing)
  ├── CandidateRanker
  └── RetrievalResultFormatter
```

No circular dependencies. Each component is instantiated once inside `TaskRetrieverPipeline.__init__`.

---

# Output Contract

The retriever layer produces `RetrievalBatchResult`. Each `TaskRetrievalResult` within it satisfies the required output shape:

```json
{
  "task_id": "task-001",
  "candidates": [
    {
      "employee_id": "emp-42",
      "name": "Jane Smith",
      "role": "Backend Engineer",
      "skills": ["Python", "FastAPI", "PostgreSQL"],
      "availability": "High",
      "experience": 5,
      "semantic_score": 0.87,
      "skill_overlap_score": 0.75,
      "combined_score": 0.822,
      "metadata": {}
    }
  ]
}
```

`retrieval_metadata` is attached to `TaskRetrievalResult` but is not part of the minimal output contract above. It is available for downstream evaluation and logging.

---

# Retrieval Metadata

`RetrievalMetadata` is produced for every task result regardless of candidate count:

```json
{
  "top_k_requested": 5,
  "top_k_returned": 3,
  "filters_applied": { "availability": "High" },
  "collection_name": "employees"
}
```

This metadata supports the Phase 2 evaluation layer (retrieval precision scoring) without requiring any changes to this spec.

---

# Testing Strategy

## Test location

```
tests/
└── retrieval/
    ├── __init__.py
    ├── test_query_builder.py
    ├── test_chroma_retrieval_service.py
    ├── test_candidate_ranker.py
    ├── test_result_formatter.py
    └── test_retrieval_pipeline.py
```

## Unit tests per component

### `test_query_builder.py`

- Valid task with all fields produces a non-empty query string
- Task with empty description still produces a query from title alone
- All fields empty raises `ValueError`
- `extract_skill_terms` returns lowercase tokens
- `extract_skill_terms` on empty task returns empty list

### `test_chroma_retrieval_service.py`

- Calls `RetrievalPipeline.retrieve_employees` with correct query and `n_results`
- Passes `filters={"availability": "High"}` when `availability_filter="High"`
- Passes `filters=None` when no filter is provided
- Returns empty list when `RetrievalPipeline` returns empty
- Propagates exceptions from `RetrievalPipeline` without swallowing them

### `test_candidate_ranker.py`

- Full skill overlap produces `skill_overlap_score = 1.0`
- Zero skill overlap produces `skill_overlap_score = 0.0`
- Partial overlap produces correct ratio
- `combined_score` is computed as `(0.6 * semantic) + (0.4 * skill_overlap)`
- Candidates are sorted by `combined_score` descending
- Empty raw results returns empty list
- Skills stored as comma-separated string are parsed correctly

### `test_result_formatter.py`

- Returns `TaskRetrievalResult` with correct `task_id` and `query_used`
- `retrieval_metadata.top_k_returned` matches actual candidate count
- `retrieval_metadata.filters_applied` is empty dict when no filter used
- Empty candidates list produces valid result (not an error)
- `collection_name` defaults to `"employees"`

### `test_retrieval_pipeline.py`

- Batch of tasks returns one `TaskRetrievalResult` per task
- Failed task is recorded in `failed_task_ids` without crashing the batch
- `successful_retrievals` count is accurate
- `top_k` parameter is forwarded to `ChromaRetrievalService`
- Empty task list returns `RetrievalBatchResult` with zero results

## Mocking strategy

- Mock `RetrievalPipeline.retrieve_employees` to return controlled raw result dicts
- Do not mock `CandidateRanker` or `TaskQueryBuilder` in pipeline tests — test them through the pipeline
- Use `unittest.mock.patch` or pytest fixtures for `RetrievalPipeline` injection

---

# Deliverables

1. Models
   - `models/retrieval.py` — `RetrievalCandidate`, `TaskRetrievalResult`, `RetrievalMetadata`, `RetrievalBatchResult`

2. Retrieval pipeline
   - `rag/retrieval/query_builder.py`
   - `rag/retrieval/chroma_retrieval_service.py`
   - `rag/retrieval/result_formatter.py`
   - `rag/retrieval/retrieval_pipeline.py`

3. Ranking logic
   - `rag/ranking/candidate_ranker.py`

4. Service structure
   - `__init__.py` files for `rag/retrieval/` and `rag/ranking/`
   - No modifications to existing `rag/retriever.py`, `rag/ingest.py`, or any service

5. Folder structure
   - As defined in the Folder Structure section above

6. Testing strategy
   - `tests/retrieval/` with five test files as specified above
