# Feature Spec: Ingestion Pipeline

## Overview

Create a data ingestion pipeline in `rag/ingest.py` that loads employee and document data, generates embeddings, and persists them to the vector database. The pipeline supports both single and bulk uploads with robust error handling, fallback mechanisms, and comprehensive logging.

**Pre-requisite:** Read `AGENTS.md` before starting.

---

## Requirements

### Core Requirements
- Implement **separate methods** for single and bulk employee ingestion
- Create an **Employee model** in `models/employee_model.py` following the same structure as `models/sprint_model.py` (dataclass with from_dict/to_dict methods and validation)
- Use the Employee model in the ingestion pipeline for data validation and processing
- Use `services/embedding_service.py` for generating embeddings
- Use `services/db_service.py` for database persistence
- Handle errors and exceptions efficiently with graceful fallbacks
- Log all operations using `logger.py` at appropriate levels
- Maintain data integrity and prevent duplicate ingestions
- Support metadata tagging for data provenance and filtering

### Data Sources

**Employee Data** (API Request):
- Received as JSON payload from HTTP requests (FastAPI endpoints)
- Single employee or bulk upload via request body
- Schema validation required on receipt
```json
{
  "id": "employee_id",
  "name": "Employee Name",
  "role": "Job Title",
  "skills": ["skill1", "skill2", ...],
  "experience": years_integer,
  "availability": "High|Medium|Low"
}
```

**Document Data** (Future - TBD):
- May be provided via API or loaded from `data/docs/`
- Will be determined in separate feature spec

---

## Implementation Details

### Employee Model (`models/employee_model.py`)
Create an Employee model following the same pattern as `models/sprint_model.py`:

- **JSON Schema**: Define `EMPLOYEE_JSON_SCHEMA` for validation
- **Dataclass**: `Employee` with fields matching the data schema
- **Methods**: `from_dict()` and `to_dict()` for serialization
- **Validation**: `validate_employee()` function that returns validated Employee instance or raises ValueError

```python
from dataclasses import dataclass
from typing import List

@dataclass
class Employee:
    id: str
    name: str
    role: str
    skills: List[str]
    experience: int
    availability: str

    @classmethod
    def from_dict(cls, data: dict) -> "Employee":
        # Implementation similar to Task.from_dict()

    def to_dict(self) -> dict:
        # Implementation similar to Task.to_dict()

def validate_employee(data: dict) -> Employee:
    # Validation logic similar to validate_sprint_plan()
```

### Class Structure
- **Class**: `IngestionPipeline`
- **Collection Names**: 
  - `"employees"` - for team member data
  - `"documents"` - for company guidelines/reference materials
- **Singleton Pattern**: Use class-level instances to reuse embedding service and database service

### Methods

#### 1. `ingest_employee(employee_data: dict) -> bool`
- **Purpose**: Add a single employee to the vector database
- **Input**:
  ```python
  {
    "id": str,
    "name": str,
    "role": str,
    "skills": List[str],
    "experience": int,
    "availability": str
  }
  ```
- **Process**:
  - Validate using `models.employee_model.validate_employee()` - return `False` if invalid
  - Create a text representation combining name, role, and skills
  - Generate embedding using `EmbeddingService.embed()`
  - Add to `"employees"` collection with metadata tags
  - Log success or failure with context
- **Return**: `True` on success, `False` on failure
- **Fallback**: If embedding fails, attempt retry up to 2 times before logging error and returning `False`
- **Metadata**: `{"source": "api_request", "type": "employee", "upload_timestamp": datetime}`

#### 2. `ingest_employees(employees_data: List[dict]) -> dict`
- **Purpose**: Add multiple employees in bulk
- **Input**: List of employee dictionaries (same schema as single ingest)
- **Process**:
  - Validate all records using `validate_employees()` (which uses Employee model)
  - Separate valid and invalid records
  - Generate embeddings for all valid employees
  - Batch insert to database using `DBService.add_documents()`
  - Log results with success/failure counts
  - Return aggregate results including errors
- **Return**:
  ```python
  {
    "total": int,
    "successful": int,
    "failed": int,
    "failed_ids": List[str],
    "errors": List[str]
  }
  ```
- **Optimization**: Use bulk embedding and batch database operations for efficiency
- **Fallback**: On network/service errors, implement exponential backoff retry (2 attempts)

#### 5. `validate_employee(employee_data: dict) -> tuple[bool, Optional[str]]`
- **Purpose**: Validate incoming employee data from API request
- **Input**: Employee dictionary from request
- **Validation Rules**:
  - `id`: Required, non-empty string, unique in collection
  - `name`: Required, non-empty string
  - `role`: Required, non-empty string
  - `skills`: Required, non-empty list of strings
  - `experience`: Required, non-negative integer (0-50 years)
  - `availability`: Required, one of ["High", "Medium", "Low"]
- **Return**: `(True, None)` if valid, `(False, error_message)` if invalid
- **Error Messages**: Clear, field-specific messages for API response feedback
- **Note**: This method should use the Employee model validation internally

#### 6. `validate_employees(employees_data: List[dict]) -> tuple[List[dict], List[tuple[int, str]]]`
- **Purpose**: Validate multiple employee records before bulk ingestion
- **Input**: List of employee dictionaries
- **Process**:
  - Validate each record individually using Employee model
  - Check for duplicate IDs within the batch
- **Return**:
  ```python
  (
    valid_employees: List[dict],
    errors: List[tuple[index, error_message]]
  )
  ```
- **Example Error**: `(2, "Employee at index 2: 'experience' must be a non-negative integer")`

#### 7. `ingest_document(document_id: str, document_text: str, metadata: Optional[dict] = None) -> bool`
- **Purpose**: Add a single company document/guideline
- **Input**:
  - `document_id`: Unique identifier
  - `document_text`: Content to be embedded
  - `metadata`: Optional tags like `{"category": "policy", "version": "1.0"}`
- **Process**:
  - Validate document_id and non-empty text
  - Generate embedding
  - Add to `"documents"` collection
  - Log with category/source metadata
- **Return**: `True` on success, `False` on failure
- **Metadata**: Merge provided metadata with `{"source": "company_docs", "type": "document", "upload_timestamp": datetime}`

#### 8. `ingest_documents(documents: List[dict]) -> dict`
- **Purpose**: Bulk ingestion of company documents
- **Input**: List of `{"id": str, "text": str, "metadata": Optional[dict]}`
- **Process**:
  - Validate all documents before ingestion
  - Generate embeddings for all documents
  - Batch insert to `"documents"` collection
  - Handle partial failures
  - Log batch summary
- **Return**: Same schema as `ingest_employees()` with counts

#### 9. `reingest_collection(collection_name: str) -> bool`
- **Purpose**: Clear and re-ingest a collection
- **Process**:
  - Clear existing collection using `DBService.clear_collection()`
  - Log operation with counts
- **Return**: `True` on complete success, `False` if any ingest fails
- **Caution**: This is destructive; log warnings before execution

---

## Error Handling & Fallback Strategy

### Validation Errors (API Request Data)
- Missing required fields → Return error tuple with field-specific message
- Invalid data types → Return error with type expectation
- Out-of-range values → Return error with valid range (e.g., "experience must be 0-50")
- Invalid enum values → Return error with allowed values (e.g., availability must be "High", "Medium", or "Low")
- Duplicate IDs (within batch) → Flag duplicate IDs in validation results
- Empty lists/strings → Reject with specific message

### Ingestion Processing Errors
- Missing required fields (after validation) → Log ERROR, skip record, append to failed list
- Invalid data types (after validation) → Log ERROR with type details, skip record

### Embedding Failures
- Network timeout → Retry up to 2 times with exponential backoff (1s, 2s)
- Model not loaded → Log ERROR, return `False`, don't retry
- Empty text → Log WARNING, skip record

### Database Failures
- Collection doesn't exist → Auto-create via `DBService.get_or_create_collection()`
- Duplicate ID → Log WARNING, skip update, continue
- Connection error → Retry up to 1 time, log ERROR, return `False`

### Logging Strategy
- **INFO**: Request received, validation complete, batch size, ingest started/completed
- **WARNING**: Skipped records, duplicate IDs detected, partial failures, retries
- **ERROR**: Validation failures, failed operations, service unavailability

---

## Integration Points

1. **Embedding Service** (`services/embedding_service.py`):
   - Call for each text that needs embedding
   - Handle errors gracefully with retry logic

2. **Database Service** (`services/db_service.py`):
   - Create "employees" and "documents" collections on first use
   - Use bulk add methods for efficiency

3. **API Layer** (`app/main.py`):
   - Expose endpoints for single and bulk employee ingestion
   - Call validation methods before passing to ingestion pipeline
   - Return validation errors with field-specific feedback to client

4. **Retrievers** (`rag/retriever.py`):
   - Query embeddings stored by this pipeline
   - Assume "employees" and "documents" collections exist and are populated

---

## Example Usage

### API Request Handler Pattern

```python
from fastapi import APIRouter, HTTPException
from rag.ingest import IngestionPipeline

pipeline = IngestionPipeline()
router = APIRouter()

@router.post("/employees/ingest-single")
async def ingest_single_employee(employee_data: dict):
    """Ingest a single employee from API request."""
    is_valid, error_msg = pipeline.validate_employee(employee_data)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)
    
    success = pipeline.ingest_employee(employee_data)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to ingest employee")
    
    return {"message": "Employee ingested successfully", "id": employee_data["id"]}

@router.post("/employees/ingest-bulk")
async def ingest_bulk_employees(employees_list: List[dict]):
    """Ingest multiple employees from API request."""
    valid_employees, errors = pipeline.validate_employees(employees_list)
    
    if errors:
        # Log validation errors but continue with valid records
        for idx, error_msg in errors:
            logger.warning(f"Validation error at index {idx}: {error_msg}")
    
    result = pipeline.ingest_employees(valid_employees)
    
    return {
        "total_received": len(employees_list),
        "total_ingested": result["successful"],
        "failed": result["failed"],
        "validation_errors": len(errors),
        "error_details": errors
    }
```

### Direct Usage

```python
from rag.ingest import IngestionPipeline

pipeline = IngestionPipeline()

# Single employee ingest with validation
employee = {
    "id": "1",
    "name": "John Doe",
    "role": "Backend Developer",
    "skills": ["Python", "FastAPI"],
    "experience": 3,
    "availability": "High"
}

is_valid, error_msg = pipeline.validate_employee(employee)
if is_valid:
    success = pipeline.ingest_employee(employee)

# Bulk employee ingest
employees_list = [...]
valid_employees, errors = pipeline.validate_employees(employees_list)
result = pipeline.ingest_employees(valid_employees)
print(f"Ingested {result['successful']} of {result['total']} employees")
```

---

## Testing Considerations

- **Validation Tests**:
  - Valid and invalid employee records
  - All validation rules (required fields, type checks, value ranges)
  - Duplicate ID detection within batch
  - Field-specific error messages
  
- **Ingestion Tests**:
  - Single and bulk ingestion with valid data
  - Partial success with mixed valid/invalid records
  - Error scenarios: network failures, embedding errors, database failures
  - Retry logic triggers correctly on transient failures
  
- **Integration Tests**:
  - API endpoint validation and error responses
  - Metadata correctly attached to stored embeddings
  - Collection auto-creation and clearing
  
- **Logging**:
  - Verify logging output captures all operations
  - Log levels appropriate for each scenario

---

## Performance Notes

- Embedding generation: ~10-50ms per text
- Bulk ingestion: Use batch sizes of 50-100 for optimal performance
- Database writes: Batch inserts are more efficient than single inserts
- Estimated load time for 100 employees + 50 documents: ~5-10 seconds

---

## Future Extensions

- Enhanced validation with Pydantic models for type safety
- Batch size optimization based on performance metrics
- Data deduplication based on employee skills/role
- Incremental updates (only update changed fields)
- Support for multiple document formats (PDF, DOCX) via API upload
- Change tracking and audit trails