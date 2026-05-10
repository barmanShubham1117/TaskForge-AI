# Feature Spec: Retrieval Pipeline

## Overview

Create a retrieval pipeline in `rag/retriever.py` that queries the vector database for employees and documents using semantic search. The pipeline supports flexible filtering, configurable result counts, multi-collection querying, and score-based ranking with robust error handling and comprehensive logging.

**Pre-requisite:** Read `AGENTS.md` before starting.

---

## Requirements

### Core Requirements
- Implement **separate methods** for employee and document retrieval
- Support **semantic search** via embedding-based similarity queries
- Support **metadata filtering** for targeted retrieval (e.g., by availability, role, skills)
- Use `services/embedding_service.py` to embed query text before retrieval
- Use `services/db_service.py` for all vector database queries
- Handle errors and exceptions efficiently with graceful fallbacks
- Log all operations using `logger.py` at appropriate levels
- Return results in a **consistent, structured format** with relevance scores
- Support **configurable result limits** (`n_results`) per query

---

## Implementation Details

### Class Structure
- **Class**: `RetrievalPipeline`
- **Collection Names**:
  - `"employees"` — for team member data
  - `"documents"` — for company guidelines/reference materials
- **Singleton Pattern**: Use class-level instances to reuse embedding service and database service

### Methods

#### 1. `retrieve_employees(query: str, n_results: int = 5, filters: Optional[dict] = None) -> List[dict]`
- **Purpose**: Find the most semantically relevant employees for a given query
- **Input**:
  - `query`: Natural language query (e.g., `"Python developer with backend experience"`)
  - `n_results`: Max number of results to return (default: 5)
  - `filters`: Optional ChromaDB `where` clause for metadata filtering (e.g., `{"availability": "High"}`)
- **Process**:
  - Validate `query` is a non-empty string
  - Generate query embedding using `EmbeddingService.embed()`
  - Call `DBService.query_documents()` on `"employees"` collection with embedding and filters
  - Attach a `relevance_score` (1 - distance) to each result
  - Sort results by `relevance_score` descending
  - Log query, filter, and result count
- **Return**: List of result dicts (see Result Schema below)
- **Fallback**: On embedding failure, retry up to 2 times with exponential backoff; return `[]` on final failure

#### 2. `retrieve_documents(query: str, n_results: int = 5, filters: Optional[dict] = None) -> List[dict]`
- **Purpose**: Find the most semantically relevant company documents for a given query
- **Input**:
  - `query`: Natural language query (e.g., `"remote work policy"`)
  - `n_results`: Max number of results to return (default: 5)
  - `filters`: Optional metadata filter (e.g., `{"category": "policy"}`)
- **Process**:
  - Validate `query` is a non-empty string
  - Generate query embedding using `EmbeddingService.embed()`
  - Call `DBService.query_documents()` on `"documents"` collection
  - Attach `relevance_score` to each result
  - Sort by `relevance_score` descending
  - Log query, filter, and result count
- **Return**: List of result dicts (see Result Schema below)
- **Fallback**: Same retry logic as `retrieve_employees()`

#### 3. `retrieve_all(query: str, n_results: int = 5) -> dict`
- **Purpose**: Query both `"employees"` and `"documents"` collections in a single call
- **Input**:
  - `query`: Natural language query
  - `n_results`: Max results per collection (default: 5)
- **Process**:
  - Embed query once and reuse for both collection queries
  - Call `retrieve_employees()` and `retrieve_documents()` with the same query
  - Return combined results grouped by collection
  - Log total results across both collections
- **Return**:
  ```python
  {
    "employees": List[dict],
    "documents": List[dict]
  }
  ```

#### 4. `retrieve_employees_by_ids(ids: List[str]) -> List[dict]`
- **Purpose**: Fetch specific employees by their IDs (non-semantic, direct lookup)
- **Input**: List of employee ID strings
- **Process**:
  - Validate `ids` is a non-empty list of non-empty strings
  - Call `DBService.get_all_documents()` and filter by IDs
  - Log found vs. requested count
- **Return**: List of result dicts for matched IDs only
- **Fallback**: Return `[]` on failure, log ERROR

#### 5. `_embed_query(query: str) -> List[float]`
- **Purpose**: Internal helper to embed a query string with retry logic
- **Process**:
  - Retry up to 2 times with exponential backoff (1s, 2s)
  - Raise on final failure after logging ERROR
- **Note**: Used internally by all retrieve methods to avoid duplicating retry logic

---

## Result Schema

All retrieval methods return results in this consistent format:

```python
{
  "id": str,                  # Document/employee ID
  "document": str,            # Raw text stored in the collection
  "metadata": dict,           # Metadata attached at ingestion time
  "distance": float,          # Raw ChromaDB distance score
  "relevance_score": float    # 1 - distance (higher = more relevant)
}
```

---

## Error Handling & Fallback Strategy

### Query Validation Errors
- Empty or None query string → Log WARNING, return `[]`
- Non-string query → Log WARNING, return `[]`
- `n_results` less than 1 → Log WARNING, default to 1

### Embedding Failures
- Network timeout → Retry up to 2 times with exponential backoff (1s, 2s)
- Model not loaded → Log ERROR, return `[]`, don't retry
- Empty text → Log WARNING, return `[]`

### Database Failures
- Collection doesn't exist → Log WARNING, return `[]` (do not auto-create on retrieval)
- No results found → Return `[]`, log INFO
- Connection error → Retry up to 1 time, log ERROR, return `[]`

### Logging Strategy
- **INFO**: Query received, collection queried, result count returned
- **WARNING**: Empty query, no results found, retries triggered
- **ERROR**: Embedding failure after retries, database failure after retries

---

## Integration Points

1. **Embedding Service** (`services/embedding_service.py`):
   - Embed query text before every semantic search
   - Reuse single embedding across multi-collection queries (`retrieve_all`)

2. **Database Service** (`services/db_service.py`):
   - Use `query_documents()` for semantic search with optional metadata filters
   - Use `get_all_documents()` for ID-based lookups

3. **Agents** (`agents/assigner_agent.py`, `agents/planner_agent.py`):
   - Call `retrieve_employees()` to find candidates for task assignment
   - Call `retrieve_documents()` to fetch relevant guidelines for planning

4. **API Layer** (`app/main.py`):
   - Expose endpoints for employee and document retrieval
   - Pass query and filter params from request to pipeline methods

5. **Ingestion Pipeline** (`rag/ingest.py`):
   - Retrieval assumes `"employees"` and `"documents"` collections are already populated

---

## Example Usage

### Agent Usage Pattern

```python
from rag.retriever import RetrievalPipeline

retriever = RetrievalPipeline()

# Find available Python developers
employees = retriever.retrieve_employees(
    query="Python backend developer",
    n_results=5,
    filters={"availability": "High"}
)

for emp in employees:
    print(emp["id"], emp["metadata"]["role"], emp["relevance_score"])

# Fetch relevant company policy
docs = retriever.retrieve_documents(
    query="remote work guidelines",
    n_results=3
)

# Query both collections at once
results = retriever.retrieve_all(query="sprint planning best practices")
print(results["employees"])
print(results["documents"])
```

### API Endpoint Pattern

```python
from fastapi import APIRouter, HTTPException
from rag.retriever import RetrievalPipeline

retriever = RetrievalPipeline()
router = APIRouter()

@router.get("/employees/search")
async def search_employees(query: str, n_results: int = 5, availability: Optional[str] = None):
    filters = {"availability": availability} if availability else None
    results = retriever.retrieve_employees(query=query, n_results=n_results, filters=filters)
    if results is None:
        raise HTTPException(status_code=500, detail="Retrieval failed")
    return {"results": results, "count": len(results)}
```

---

## Testing Considerations

- **Retrieval Tests**:
  - Valid query returns ranked results with `relevance_score`
  - `n_results` cap is respected
  - Metadata filters correctly narrow results
  - Empty collection returns `[]` without error

- **Validation Tests**:
  - Empty/None query returns `[]`
  - Invalid `n_results` defaults gracefully

- **Error Scenario Tests**:
  - Embedding failure triggers retry and returns `[]` on exhaustion
  - Database failure returns `[]` and logs ERROR
  - `retrieve_all` returns partial results if one collection fails

- **Logging**:
  - INFO logged for every successful query with result count
  - WARNING logged for empty queries and no-result scenarios
  - ERROR logged for service failures

---

## Performance Notes

- Query embedding: ~10-50ms per query
- Embed query once and reuse across `retrieve_all()` to avoid redundant model calls
- `n_results` should be kept low (5-10) for agent use cases to minimize latency
- ChromaDB semantic search on collections of ~1000 records: <50ms

---

## Future Extensions

- Score threshold filtering (e.g., only return results with `relevance_score > 0.7`)
- Hybrid search combining semantic + keyword (BM25) scoring
- Cross-collection re-ranking using a unified relevance model
- Caching frequent queries to reduce embedding and DB overhead
- Pagination support for large result sets
