import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add project root to sys.path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


from logger import get_logger
from services.db_service import DBService
from services.embedding_service import EmbeddingService

logger = get_logger(__name__)


class RetrievalPipeline:
    """Retrieval pipeline for semantic search across employees and documents."""

    def __init__(self) -> None:
        self.embedding_service = EmbeddingService()
        self.db_service = DBService()
        self.employees_collection = "employees"
        self.documents_collection = "documents"

    def _embed_query(self, query: str) -> List[float]:
        """Embed query string with retry logic."""
        for attempt in range(3):  # 0, 1, 2
            try:
                return self.embedding_service.embed(query)
            except Exception as error:
                if attempt < 2:
                    wait_time = 2 ** attempt  # 1s, 2s
                    logger.warning(f"Query embedding attempt {attempt + 1} failed: {error}. Retrying in {wait_time}s")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Query embedding failed after 3 attempts: {error}")
                    raise

    def _validate_query(self, query: str, n_results: int) -> int:
        """Validate query parameters and return adjusted n_results."""
        if not query or not isinstance(query, str) or not query.strip():
            logger.warning("Empty or invalid query provided")
            return 0  # Signal to return empty list

        if not isinstance(n_results, int) or n_results < 1:
            logger.warning(f"Invalid n_results {n_results}, defaulting to 1")
            n_results = 1

        return n_results

    def _format_results(self, raw_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Format raw ChromaDB results with relevance scores."""
        formatted = []
        for result in raw_results:
            relevance_score = 1.0 - (result.get("distance", 0.0))
            formatted.append({
                "id": result.get("id", ""),
                "document": result.get("document", ""),
                "metadata": result.get("metadata", {}),
                "distance": result.get("distance", 0.0),
                "relevance_score": relevance_score,
            })
        # Sort by relevance_score descending
        formatted.sort(key=lambda x: x["relevance_score"], reverse=True)
        return formatted

    def _search_collection(self, collection_name: str, embedding: List[float], n_results: int, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Search a specific collection using an existing embedding and optional filters."""
        raw_results = self.db_service.query_documents(
            collection_name=collection_name,
            query_embeddings=[embedding],
            n_results=n_results,
            where=filters
        )
        return self._format_results(raw_results)

    def retrieve_employees(self, query: str, n_results: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Retrieve semantically relevant employees."""
        n_results = self._validate_query(query, n_results)
        if n_results == 0:
            return []

        logger.info(f"Retrieving employees for query: '{query}' (n_results={n_results}, filters={filters})")

        try:
            embedding = self._embed_query(query)
            formatted_results = self._search_collection(self.employees_collection, embedding, n_results, filters)
            logger.info(f"Retrieved {len(formatted_results)} employees")
            return formatted_results
        except Exception as error:
            logger.error(f"Failed to retrieve employees: {error}")
            return []

    def retrieve_documents(self, query: str, n_results: int = 5, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Retrieve semantically relevant documents."""
        n_results = self._validate_query(query, n_results)
        if n_results == 0:
            return []

        logger.info(f"Retrieving documents for query: '{query}' (n_results={n_results}, filters={filters})")

        try:
            embedding = self._embed_query(query)
            formatted_results = self._search_collection(self.documents_collection, embedding, n_results, filters)
            logger.info(f"Retrieved {len(formatted_results)} documents")
            return formatted_results
        except Exception as error:
            logger.error(f"Failed to retrieve documents: {error}")
            return []

    def retrieve_all(self, query: str, n_results: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        """Retrieve from both employees and documents collections."""
        n_results = self._validate_query(query, n_results)
        if n_results == 0:
            return {"employees": [], "documents": []}

        logger.info(f"Retrieving all for query: '{query}' (n_results={n_results})")

        try:
            embedding = self._embed_query(query)  # Embed once, reuse

            employees = self._search_collection(self.employees_collection, embedding, n_results)
            documents = self._search_collection(self.documents_collection, embedding, n_results)

            total_results = len(employees) + len(documents)
            logger.info(f"Retrieved {total_results} total results ({len(employees)} employees, {len(documents)} documents)")

            return {
                "employees": employees,
                "documents": documents
            }
        except Exception as error:
            logger.error(f"Failed to retrieve all: {error}")
            return {"employees": [], "documents": []}

    def retrieve_employees_by_ids(self, ids: List[str]) -> List[Dict[str, Any]]:
        """Retrieve specific employees by IDs."""
        if not ids or not isinstance(ids, list) or not all(isinstance(id_, str) and id_.strip() for id_ in ids):
            logger.warning("Invalid or empty IDs list provided")
            return []

        logger.info(f"Retrieving employees by IDs: {ids}")

        try:
            all_docs = self.db_service.get_all_documents(self.employees_collection)
            matched = [doc for doc in all_docs if doc["id"] in ids]

            # Add relevance_score for consistency (though not applicable here)
            for doc in matched:
                doc["distance"] = 0.0
                doc["relevance_score"] = 1.0

            logger.info(f"Found {len(matched)} of {len(ids)} requested employees")
            return matched
        except Exception as error:
            logger.error(f"Failed to retrieve employees by IDs: {error}")
            return []