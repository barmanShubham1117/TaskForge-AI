import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Add project root to sys.path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from logger import get_logger
from models.employee_model import Employee, validate_employee
from services.db_service import DBService
from services.embedding_service import EmbeddingService

logger = get_logger(__name__)


class IngestionPipeline:
    """Data ingestion pipeline for employees and documents with embedding and persistence."""

    def __init__(self) -> None:
        self.embedding_service = EmbeddingService()
        self.db_service = DBService()
        self.employees_collection = "employees"
        self.documents_collection = "documents"

    def _create_employee_text(self, employee: Dict[str, Any]) -> str:
        """Create a rich natural-language representation of an employee for semantic search and embeddings."""

        name = employee.get("name", "")
        role = employee.get("role", "")
        experience = employee.get("experience", 0)
        availability = employee.get("availability", "")
        skills = employee.get("skills", [])
        additional_info = employee.get("additional_info", "")

        skills_text = ", ".join(skills)

        return f"""{name} is a {role} with {experience} years of professional experience. Core skills include {skills_text}. Availability status is {availability}. Additional background: {additional_info or "N/A"}. This employee is suitable for projects related to {skills_text}.""".strip()

    def _retry_embedding(self, text: str, max_retries: int = 2) -> List[float]:
        """Generate embedding with retry logic and exponential backoff."""
        for attempt in range(max_retries + 1):
            try:
                return self.embedding_service.embed(text)
            except Exception as error:
                if attempt < max_retries:
                    wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s
                    logger.warning(f"Embedding attempt {attempt + 1} failed: {error}. Retrying in {wait_time}s")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Embedding failed after {max_retries + 1} attempts: {error}")
                    raise

    def _retry_db_operation(self, operation: callable, *args, max_retries: int = 1) -> Any:
        """Retry database operations with backoff."""
        for attempt in range(max_retries + 1):
            try:
                return operation(*args)
            except Exception as error:
                if attempt < max_retries:
                    wait_time = 1  # Simple 1s retry for DB
                    logger.warning(f"DB operation attempt {attempt + 1} failed: {error}. Retrying in {wait_time}s")
                    time.sleep(wait_time)
                else:
                    logger.error(f"DB operation failed after {max_retries + 1} attempts: {error}")
                    raise

    def validate_employee(self, employee_data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate incoming employee data from API request."""
        try:
            validate_employee(employee_data)
            return True, None
        except ValueError as error:
            return False, str(error)

    def validate_employees(self, employees_data: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Tuple[int, str]]]:
        """Validate multiple employee records before bulk ingestion."""
        valid_employees = []
        errors = []
        seen_ids = set()

        for index, employee_data in enumerate(employees_data):
            try:
                validated_employee = validate_employee(employee_data)
                emp_id = validated_employee.id

                if emp_id in seen_ids:
                    errors.append((index, f"Duplicate employee ID '{emp_id}' within batch"))
                    continue

                seen_ids.add(emp_id)
                valid_employees.append(employee_data)

            except ValueError as error:
                errors.append((index, f"Employee at index {index}: {error}"))

        return valid_employees, errors

    def ingest_employee(self, employee_data: Dict[str, Any]) -> bool:
        """Add a single employee to the vector database."""
        try:
            # Validate
            validated_employee = validate_employee(employee_data)

            # Create text representation
            text = self._create_employee_text(employee_data)

            # Generate embedding with retry
            embedding = self._retry_embedding(text)

            # Prepare metadata
            metadata = {
                "source": "api_request",
                "type": "employee",
                "upload_timestamp": datetime.now().isoformat(),
                "name": validated_employee.name,
                "email": validated_employee.email,
                "availability": validated_employee.availability,
                "experience": validated_employee.experience,
                "role": validated_employee.role,
                "additional_info": validated_employee.additional_info,
            }

            # Add to database with retry
            self._retry_db_operation(
                self.db_service.add_document,
                self.employees_collection,
                validated_employee.id,
                text,
                embedding,
                metadata
            )

            logger.info(f"Successfully ingested employee '{validated_employee.id}'")
            return True

        except Exception as error:
            logger.error(f"Failed to ingest employee: {error}")
            return False

    def ingest_employees(self, employees_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Add multiple employees in bulk."""
        total = len(employees_data)
        if total == 0:
            return {"total": 0, "successful": 0, "failed": 0, "failed_ids": [], "errors": []}

        logger.info(f"Starting bulk ingestion of {total} employees")

        successful = 0
        failed_ids = []
        errors = []

        # Process in batches for efficiency
        batch_size = 50
        for i in range(0, total, batch_size):
            batch = employees_data[i:i + batch_size]
            batch_ids = []
            batch_texts = []
            batch_embeddings = []
            batch_metadatas = []

            for employee_data in batch:
                try:
                    validated_employee = validate_employee(employee_data)
                    text = self._create_employee_text(employee_data)
                    embedding = self._retry_embedding(text)

                    metadata = {
                        "source": "api_request",
                        "type": "employee",
                        "upload_timestamp": datetime.now().isoformat(),
                        "name": validated_employee.name,
                        "email": validated_employee.email,
                        "availability": validated_employee.availability,
                        "experience": validated_employee.experience,
                        "role": validated_employee.role,
                        "additional_info": validated_employee.additional_info,
                    }

                    batch_ids.append(validated_employee.id)
                    batch_texts.append(text)
                    batch_embeddings.append(embedding)
                    batch_metadatas.append(metadata)

                except Exception as error:
                    failed_ids.append(employee_data.get("id", f"index_{i + len(batch_ids)}"))
                    errors.append(str(error))
                    continue

            # Bulk insert batch
            if batch_ids:
                try:
                    self._retry_db_operation(
                        self.db_service.add_documents,
                        self.employees_collection,
                        batch_ids,
                        batch_texts,
                        batch_embeddings,
                        batch_metadatas
                    )
                    successful += len(batch_ids)
                except Exception as error:
                    logger.error(f"Failed to bulk insert batch: {error}")
                    failed_ids.extend(batch_ids)
                    errors.extend([str(error)] * len(batch_ids))

        logger.info(f"Bulk ingestion completed: {successful}/{total} successful")
        return {
            "total": total,
            "successful": successful,
            "failed": total - successful,
            "failed_ids": failed_ids,
            "errors": errors
        }

    def ingest_document(self, document_id: str, document_text: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Add a single company document/guideline."""
        try:
            if not document_id or not document_id.strip():
                raise ValueError("Document ID cannot be empty")
            if not document_text or not document_text.strip():
                raise ValueError("Document text cannot be empty")

            # Generate embedding with retry
            embedding = self._retry_embedding(document_text)

            # Prepare metadata
            doc_metadata = {
                "source": "company_docs",
                "type": "document",
                "upload_timestamp": datetime.now().isoformat(),
            }
            if metadata:
                doc_metadata.update(metadata)

            # Add to database with retry
            self._retry_db_operation(
                self.db_service.add_document,
                self.documents_collection,
                document_id,
                document_text,
                embedding,
                doc_metadata
            )

            logger.info(f"Successfully ingested document '{document_id}'")
            return True

        except Exception as error:
            logger.error(f"Failed to ingest document '{document_id}': {error}")
            return False

    def ingest_documents(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Bulk ingestion of company documents."""
        total = len(documents)
        if total == 0:
            return {"total": 0, "successful": 0, "failed": 0, "failed_ids": [], "errors": []}

        logger.info(f"Starting bulk ingestion of {total} documents")

        successful = 0
        failed_ids = []
        errors = []

        # Process in batches
        batch_size = 50
        for i in range(0, total, batch_size):
            batch = documents[i:i + batch_size]
            batch_ids = []
            batch_texts = []
            batch_embeddings = []
            batch_metadatas = []

            for doc in batch:
                doc_id = doc.get("id", "").strip()
                doc_text = doc.get("text", "").strip()
                doc_metadata = doc.get("metadata", {})

                try:
                    if not doc_id:
                        raise ValueError("Document ID is required")
                    if not doc_text:
                        raise ValueError("Document text is required")

                    embedding = self._retry_embedding(doc_text)

                    full_metadata = {
                        "source": "company_docs",
                        "type": "document",
                        "upload_timestamp": datetime.now().isoformat(),
                    }
                    if doc_metadata:
                        full_metadata.update(doc_metadata)

                    batch_ids.append(doc_id)
                    batch_texts.append(doc_text)
                    batch_embeddings.append(embedding)
                    batch_metadatas.append(full_metadata)

                except Exception as error:
                    failed_ids.append(doc_id or f"index_{i + len(batch_ids)}")
                    errors.append(str(error))
                    continue

            # Bulk insert batch
            if batch_ids:
                try:
                    self._retry_db_operation(
                        self.db_service.add_documents,
                        self.documents_collection,
                        batch_ids,
                        batch_texts,
                        batch_embeddings,
                        batch_metadatas
                    )
                    successful += len(batch_ids)
                except Exception as error:
                    logger.error(f"Failed to bulk insert document batch: {error}")
                    failed_ids.extend(batch_ids)
                    errors.extend([str(error)] * len(batch_ids))

        logger.info(f"Bulk document ingestion completed: {successful}/{total} successful")
        return {
            "total": total,
            "successful": successful,
            "failed": total - successful,
            "failed_ids": failed_ids,
            "errors": errors
        }

    def reingest_collection(self, collection_name: str) -> bool:
        """Clear and re-ingest a collection."""
        try:
            logger.warning(f"Clearing collection '{collection_name}' for re-ingestion")
            self._retry_db_operation(self.db_service.clear_collection, collection_name)
            logger.info(f"Successfully cleared collection '{collection_name}'")
            return True
        except Exception as error:
            logger.error(f"Failed to reingest collection '{collection_name}': {error}")
            return False