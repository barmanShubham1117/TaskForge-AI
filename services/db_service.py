"""
Database Service

Provides a unified interface for ChromaDB operations with persistent storage.
Implements singleton pattern for efficient client reuse and comprehensive CRUD operations.
"""

import sys
from pathlib import Path
from typing import List, Optional, Dict, Any

import chromadb
from chromadb import Collection

# Add project root to sys.path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from logger import get_logger

logger = get_logger(__name__)


class DBService:
    """
    Service for managing ChromaDB operations with persistent storage.
    
    Implements singleton pattern for client reuse and provides comprehensive
    collection management and CRUD operations.
    """
    
    _client: Optional[chromadb.PersistentClient] = None
    _data_path: Path = Path(__file__).parent.parent / "chroma_data"
    
    @classmethod
    def _get_client(cls) -> chromadb.PersistentClient:
        """
        Get or create the persistent ChromaDB client.
        
        Returns:
            chromadb.PersistentClient: The persistent client instance
            
        Raises:
            RuntimeError: If client initialization fails
        """
        if cls._client is None:
            try:
                cls._data_path.mkdir(exist_ok=True)
                cls._client = chromadb.PersistentClient(path=str(cls._data_path))
                logger.info(f"Initialized ChromaDB client with data path: {cls._data_path}")
            except Exception as e:
                logger.error(f"Failed to initialize ChromaDB client: {e}", exc_info=True)
                raise RuntimeError(f"Failed to initialize ChromaDB client: {e}") from e
        return cls._client
    
    def get_or_create_collection(self, collection_name: str, metadata: Optional[Dict[str, Any]] = None) -> Collection:
        """
        Get an existing collection or create a new one.
        
        Args:
            collection_name: Name of the collection
            metadata: Optional metadata for the collection
            
        Returns:
            Collection: The ChromaDB collection
            
        Raises:
            ValueError: If collection_name is empty
            RuntimeError: If collection creation fails
        """
        if not collection_name or not collection_name.strip():
            logger.warning("Attempted to get/create collection with empty name")
            raise ValueError("Collection name cannot be empty")
        
        client = self._get_client()
        
        try:
            collection = client.get_or_create_collection(
                name=collection_name,
                metadata=metadata
            )
            logger.info(f"Retrieved or created collection: {collection_name}")
            return collection
        except Exception as e:
            logger.error(f"Failed to get/create collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to get/create collection '{collection_name}': {e}") from e
    
    def add_document(self, collection_name: str, document_id: str, document: str, 
                    embedding: List[float], metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Add a single document to a collection.
        
        Args:
            collection_name: Name of the collection
            document_id: Unique identifier for the document
            document: Text content of the document
            embedding: Vector embedding for the document
            metadata: Optional metadata for the document
            
        Raises:
            ValueError: If inputs are invalid
            RuntimeError: If addition fails
        """
        if not document_id or not document_id.strip():
            logger.warning("Attempted to add document with empty ID")
            raise ValueError("Document ID cannot be empty")
        
        if not document or not document.strip():
            logger.warning("Attempted to add empty document")
            raise ValueError("Document content cannot be empty")
        
        if not embedding or not isinstance(embedding, list):
            logger.warning("Attempted to add document with invalid embedding")
            raise ValueError("Embedding must be a non-empty list of floats")
        
        collection = self.get_or_create_collection(collection_name)
        
        try:
            collection.upsert(
                ids=[document_id],
                documents=[document],
                embeddings=[embedding],
                metadatas=[metadata] if metadata else None
            )
            logger.info(f"Added document '{document_id}' to collection '{collection_name}'")
        except Exception as e:
            logger.error(f"Failed to add document '{document_id}' to collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to add document '{document_id}': {e}") from e
    
    def add_documents(self, collection_name: str, ids: List[str], documents: List[str], 
                     embeddings: List[List[float]], metadatas: Optional[List[Optional[Dict[str, Any]]]] = None) -> None:
        """
        Add multiple documents to a collection in bulk.
        
        Args:
            collection_name: Name of the collection
            ids: List of unique document identifiers
            documents: List of document texts
            embeddings: List of document embeddings
            metadatas: Optional list of metadata dictionaries
            
        Raises:
            ValueError: If input lists have mismatched lengths or invalid data
            RuntimeError: If bulk addition fails
        """
        # Validate input lengths
        lengths = [len(ids), len(documents), len(embeddings)]
        if len(set(lengths)) != 1:
            logger.warning(f"Mismatched input lengths: ids={len(ids)}, documents={len(documents)}, embeddings={len(embeddings)}")
            raise ValueError("All input lists (ids, documents, embeddings) must have the same length")
        
        if metadatas and len(metadatas) != len(ids):
            logger.warning(f"Metadata list length ({len(metadatas)}) doesn't match document count ({len(ids)})")
            raise ValueError("Metadata list length must match document count")
        
        # Validate individual items
        for i, doc_id in enumerate(ids):
            if not doc_id or not doc_id.strip():
                logger.warning(f"Empty document ID at index {i}")
                raise ValueError(f"Document ID at index {i} cannot be empty")
            
            if not documents[i] or not documents[i].strip():
                logger.warning(f"Empty document content at index {i}")
                raise ValueError(f"Document content at index {i} cannot be empty")
            
            if not embeddings[i] or not isinstance(embeddings[i], list):
                logger.warning(f"Invalid embedding at index {i}")
                raise ValueError(f"Embedding at index {i} must be a non-empty list of floats")
        
        collection = self.get_or_create_collection(collection_name)
        
        try:
            collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas
            )
            logger.info(f"Added {len(ids)} documents to collection '{collection_name}'")
        except Exception as e:
            logger.error(f"Failed to add {len(ids)} documents to collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to add documents to collection '{collection_name}': {e}") from e
    
    def get_all_documents(self, collection_name: str) -> List[Dict[str, Any]]:
        """
        Retrieve all documents from a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            List of document dictionaries with id, document, metadata, and embedding info
            
        Raises:
            ValueError: If collection_name is invalid
            RuntimeError: If retrieval fails
        """
        if not collection_name or not collection_name.strip():
            logger.warning("Attempted to get documents from collection with empty name")
            raise ValueError("Collection name cannot be empty")
        
        collection = self.get_or_create_collection(collection_name)
        
        try:
            results = collection.get(include=["documents", "metadatas", "embeddings"])
            
            ids = results.get("ids", [])
            documents_list = results.get("documents", [])
            metadatas = results.get("metadatas", [])
            embeddings = results.get("embeddings", [])
            
            documents = []
            for i, doc_id in enumerate(ids):
                doc = {
                    "id": doc_id,
                    "document": documents_list[i] if i < len(documents_list) else "",
                    "metadata": metadatas[i] if i < len(metadatas) else None,
                    "has_embedding": i < len(embeddings) and embeddings[i] is not None
                }
                documents.append(doc)
            
            logger.info(f"Retrieved {len(documents)} documents from collection '{collection_name}'")
            return documents
        except Exception as e:
            logger.error(f"Failed to retrieve documents from collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to retrieve documents from collection '{collection_name}': {e}") from e
    
    def query_documents(self, collection_name: str, query_embeddings: Optional[List[List[float]]] = None, 
                       query_text: Optional[str] = None, n_results: int = 10,
                       where: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Query documents by embeddings, text, or both.
        
        Args:
            collection_name: Name of the collection
            query_embeddings: Optional list of query embeddings
            query_text: Optional query text for keyword search
            n_results: Maximum number of results to return
            where: Optional metadata filter for the query
            
        Returns:
            List of query result dictionaries with documents, scores, and metadata
            
        Raises:
            ValueError: If inputs are invalid
            RuntimeError: If query fails
        """
        if not collection_name or not collection_name.strip():
            logger.warning("Attempted to query collection with empty name")
            raise ValueError("Collection name cannot be empty")
        
        if query_embeddings is None and query_text is None:
            logger.warning("Attempted to query without embeddings or text")
            raise ValueError("Either query_embeddings or query_text must be provided")
        
        collection = self.get_or_create_collection(collection_name)
        
        try:
            # Determine query parameters
            query_params = {"n_results": n_results, "include": ["documents", "metadatas", "distances"]}
            
            if query_embeddings is not None:
                query_params["query_embeddings"] = query_embeddings
            if query_text is not None:
                query_params["query_texts"] = [query_text]
            if where is not None:
                query_params["where"] = where
            
            results = collection.query(**query_params)
            
            # Format results
            formatted_results = []
            for i, doc_id in enumerate(results.get("ids", [[]])[0] if results.get("ids") else []):
                result = {
                    "id": doc_id,
                    "document": results.get("documents", [[]])[0][i] if results.get("documents") else "",
                    "metadata": results.get("metadatas", [[]])[0][i] if results.get("metadatas") else None,
                    "distance": results.get("distances", [[]])[0][i] if results.get("distances") else None
                }
                formatted_results.append(result)
            
            logger.info(f"Queried collection '{collection_name}' and found {len(formatted_results)} results")
            return formatted_results
        except Exception as e:
            logger.error(f"Failed to query collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to query collection '{collection_name}': {e}") from e
    
    def update_document(self, collection_name: str, document_id: str, document: Optional[str] = None,
                       embedding: Optional[List[float]] = None, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Update an existing document in a collection.
        
        Args:
            collection_name: Name of the collection
            document_id: ID of the document to update
            document: Optional new document text
            embedding: Optional new embedding
            metadata: Optional new metadata
            
        Raises:
            ValueError: If inputs are invalid
            RuntimeError: If update fails
        """
        if not document_id or not document_id.strip():
            logger.warning("Attempted to update document with empty ID")
            raise ValueError("Document ID cannot be empty")
        
        if document is None and embedding is None and metadata is None:
            logger.warning("Attempted to update document with no changes")
            raise ValueError("At least one of document, embedding, or metadata must be provided")
        
        collection = self.get_or_create_collection(collection_name)
        
        try:
            # Check if document exists
            existing = collection.get(ids=[document_id], include=["documents", "metadatas", "embeddings"])
            if not existing.get("ids"):
                logger.warning(f"Document '{document_id}' not found in collection '{collection_name}'")
                raise ValueError(f"Document '{document_id}' not found in collection '{collection_name}'")
            
            # Prepare update data
            update_data = {"ids": [document_id]}
            
            if document is not None:
                update_data["documents"] = [document]
            
            if embedding is not None:
                update_data["embeddings"] = [embedding]
            
            if metadata is not None:
                update_data["metadatas"] = [metadata]
            
            collection.update(**update_data)
            logger.info(f"Updated document '{document_id}' in collection '{collection_name}'")
        except ValueError:
            raise  # Re-raise ValueError for not found
        except Exception as e:
            logger.error(f"Failed to update document '{document_id}' in collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to update document '{document_id}': {e}") from e
    
    def delete_document(self, collection_name: str, document_id: str) -> None:
        """
        Delete a document from a collection.
        
        Args:
            collection_name: Name of the collection
            document_id: ID of the document to delete
            
        Raises:
            ValueError: If document_id is invalid
            RuntimeError: If deletion fails
        """
        if not document_id or not document_id.strip():
            logger.warning("Attempted to delete document with empty ID")
            raise ValueError("Document ID cannot be empty")
        
        collection = self.get_or_create_collection(collection_name)
        
        try:
            collection.delete(ids=[document_id])
            logger.info(f"Deleted document '{document_id}' from collection '{collection_name}'")
        except Exception as e:
            logger.error(f"Failed to delete document '{document_id}' from collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to delete document '{document_id}': {e}") from e
    
    def clear_collection(self, collection_name: str) -> None:
        """
        Clear all documents from a collection while preserving the collection.
        
        Args:
            collection_name: Name of the collection
            
        Raises:
            ValueError: If collection_name is invalid
            RuntimeError: If clearing fails
        """
        if not collection_name or not collection_name.strip():
            logger.warning("Attempted to clear collection with empty name")
            raise ValueError("Collection name cannot be empty")
        
        collection = self.get_or_create_collection(collection_name)
        
        try:
            all_docs = collection.get()
            if all_docs["ids"]:
                collection.delete(ids=all_docs["ids"])  # Delete all documents
                logger.info(f"Cleared all documents from collection '{collection_name}'")
            else:
                logger.info(f"Collection '{collection_name}' is already empty")
        except Exception as e:
            logger.error(f"Failed to clear collection '{collection_name}': {e}", exc_info=True)
            raise RuntimeError(f"Failed to clear collection '{collection_name}': {e}") from e