# Feature Spec: Database Service

## Overview

Create a dedicated database service in `services/db_service.py` that encapsulates all ChromaDB interactions. The service should use a persistent Chroma client storing data under the `chroma_data` directory, while providing a clean, reusable interface for the rest of the application.

**Pre-requisite:** Read `AGENTS.md` before starting.

---

## Requirements

### Core Requirements
- Use **ChromaDB** for persistence
- Store Chroma data in `chroma_data` directory
- Use a persistent, singleton-style Chroma client so the database connection is initialized only once
- Provide explicit methods for collection management and CRUD/query operations
- Use `logger.py` for structured service-level logging
- Add proper exception handling for all database operations
- Keep the service isolated from agent and API logic

### Method Requirements
The service should expose the following methods:

1. `get_or_create_collection(collection_name: str, metadata: Optional[dict] = None) -> Collection`
   - Create or return an existing collection
   - Ensure persistent collection storage under the configured directory
   - Log collection creation and lookup events

2. `add_document(collection_name: str, document_id: str, document: str, embedding: List[float], metadata: Optional[dict] = None) -> None`
   - Add a single document record to a collection
   - Store `id`, `document`, `embedding`, and optional `metadata`
   - Handle duplicates or invalid input gracefully

3. `add_documents(collection_name: str, ids: List[str], documents: List[str], embeddings: List[List[float]], metadatas: Optional[List[Optional[dict]]] = None) -> None`
   - Add multiple documents in bulk
   - Validate matching lengths across ids/documents/embeddings
   - Use batch inserts for efficiency

4. `get_all_documents(collection_name: str) -> List[dict]`
   - Retrieve all documents from a collection
   - Return document records with ids, texts, metadata, and embedding indicators

5. `query_documents(collection_name: str, query_embeddings: Optional[List[List[float]]] = None, query_text: Optional[str] = None, n_results: int = 10) -> List[dict]`
   - Query documents by embeddings, keywords, or both
   - Support combined retrieval when both arguments are provided
   - Return ranking results with similarity scores and metadata

6. `update_document(collection_name: str, document_id: str, document: Optional[str] = None, embedding: Optional[List[float]] = None, metadata: Optional[dict] = None) -> None`
   - Update an existing document entry
   - Support partial updates for text, embedding, or metadata
   - Handle missing document ids gracefully

7. `delete_document(collection_name: str, document_id: str) -> None`
   - Remove a single document by id
   - Log deletion success and failures

8. `clear_collection(collection_name: str) -> None`
   - Remove all items from a collection
   - Preserve collection schema/setup while clearing stored contents

---

## Implementation Details

### Class Structure
- **Class**: `DBService`
- **Singleton Pattern**: Use a class-level client instance to ensure the Chroma client and storage path are initialized once
- **Logger**: Use `from logger import get_logger`
- **Configuration**: Persist the client using `chroma_data` path, ideally via `Path(__file__).parent.parent / "chroma_data"`

### Error Handling
- Raise `ValueError` for invalid input such as empty IDs or mismatched bulk list lengths
- Catch Chroma-specific exceptions and re-raise as service-level exceptions if needed
- Log exceptions with context and severity
- Return empty lists or `None` only when semantically appropriate, never swallow unexpected failures silently

### Logging
- Log at INFO level for normal operations (`collection created`, `document added`, `query executed`)
- Log at WARNING level for recoverable issues (`document already exists`, `collection missing`) and invalid request data
- Log at ERROR level for exceptions and database failures

---

## Integration Notes

- The service should be imported by the RAG layer and any part of the app requiring persistence
- Agents should not handle raw Chroma client creation; they should use `DBService` instead
- Keep retrieval and embedding logic separate: `DBService` only persists and queries vectors, while embedding generation is handled by `services/embedding_service.py`

---

## Testing Considerations

- Verify client persistence and collection reuse across service instances
- Validate all methods with valid and invalid inputs
- Test bulk insert validation for mismatched lengths
- Confirm query behavior for embedding-only, keyword-only, and combined queries
- Ensure update/delete/clear operations behave correctly
- Confirm logging output exists for success and failure paths

---

## Future Extensions

- Add collection metadata and schema management
- Support metadata-only filtering in queries
- Add pagination for `get_all_documents`
- Add soft-delete support and audit trails
- Add explicit schema validation for metadata fields