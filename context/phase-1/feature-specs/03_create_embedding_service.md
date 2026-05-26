# Feature Spec: Embedding Service

## Overview

Create a reusable embedding service that converts text input into vector embeddings using SentenceTransformer. The service will be shared across the RAG system and agents to ensure consistent embeddings and efficient model usage.

**Pre-requisite:** Read `AGENTS.md` before starting.

---

## Requirements

### Core Requirements
1. **Model**: Use `SentenceTransformer("BAAI/bge-small-en")`
2. **Architecture**: Class-based approach with singleton-style shared model
3. **Loading**: Model fetched and loaded only once on first use (lazy initialization)
4. **Function**: Takes text as input, generates embedding vector
5. **Output Format**: Convert NumPy array to Python list for JSON serialization
6. **Type Hints**: Full type hints on all methods
7. **Error Handling**: Graceful handling of:
   - Empty/None input
   - Network issues during model download
   - Invalid text formats

### Code Standards Compliance
- Located in `services/embedding_service.py` (per code standards)
- No direct use of global state (use class attributes instead)
- Isolated and reusable (no agent or API logic mixed in)
- Deterministic output for same input

---

## Implementation Details

### Class Structure
- **Class**: `EmbeddingService`
- **Singleton Pattern**: Use class variable to store shared model instance
- **Method**: `embed(text: str) -> List[float]`
  - Input: text string
  - Output: list of floats representing embedding vector
  - Validates input before processing

### File Location
- **Path**: `services/embedding_service.py`
- **Usage**: Import in RAG retriever and agents as needed

---

## Functional Specification

### Method Signature
```python
def embed(self, text: str) -> List[float]:
    """
    Generate embedding vector for input text.
    
    Args:
        text: Input text to embed
        
    Returns:
        List of floats representing the embedding vector
        
    Raises:
        ValueError: If text is empty or None
    """
```

### Singleton Access Pattern
The model should be initialized on first call and reused thereafter:
- First call: Downloads and loads model (~100-200MB)
- Subsequent calls: Use cached model instance

---

## Integration Points

1. **RAG System** (`rag/retriever.py`):
   - Use `EmbeddingService.embed()` to embed queries
   - Use same service to embed documents during ingestion

2. **Agent System** (`agents/`):
   - May use for task similarity comparisons
   - Should not instantiate multiple service instances

3. **Chroma Vector DB** (`rag/chromadb_client.py`):
   - Embeddings produced by this service stored in vector DB

---

## Testing Considerations

- Test with various text lengths
- Verify model loads only once
- Validate numpy array to list conversion
- Test error cases (empty string, None, very long text)
- Benchmark embedding time for typical inputs

---

## Performance Notes

- Model loading: ~2-5 seconds (first time only)
- Embedding generation: ~10-50ms per text depending on length
- Model size: ~100-200MB
- Batch processing: Service supports single text; batch handled by caller

---

## Future Extensions

- Support for batch embedding (embed multiple texts efficiently)
- Caching of frequently embedded texts
- Alternative model selection
- Embedding dimension configuration