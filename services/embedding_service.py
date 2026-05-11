"""
Embedding Service

Provides a reusable service for converting text into vector embeddings using SentenceTransformer.
Implements lazy loading with singleton-style model sharing.
"""

import sys
from pathlib import Path
from typing import List

from sentence_transformers import SentenceTransformer

# Add project root to sys.path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from logger import get_logger

logger = get_logger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings using SentenceTransformer.
    
    Implements lazy loading and singleton pattern for efficient model reuse.
    Model is loaded only on first use and shared across all instances.
    """
    
    _model: SentenceTransformer | None = None
    _model_name: str = "BAAI/bge-small-en"
    
    @classmethod
    def _load_model(cls) -> SentenceTransformer:
        """
        Load the embedding model with lazy initialization.
        
        Returns:
            SentenceTransformer: The loaded model instance
            
        Raises:
            RuntimeError: If model fails to load
        """
        if cls._model is None:
            logger.info(f"Loading embedding model: {cls._model_name}")
            try:
                try:
                    cls._model = SentenceTransformer(cls._model_name, local_files_only=True)
                    logger.info(f"Loaded embedding model from local cache: {cls._model_name}")
                except Exception:
                    logger.info(f"Embedding model not available in local cache; downloading: {cls._model_name}")
                    cls._model = SentenceTransformer(cls._model_name)
                logger.info(f"Successfully loaded embedding model: {cls._model_name}")
            except Exception as e:
                logger.error(f"Failed to load embedding model {cls._model_name}: {e}", exc_info=True)
                raise RuntimeError(f"Failed to load embedding model {cls._model_name}: {e}") from e
        return cls._model
    
    def embed(self, text: str) -> List[float]:
        """
        Generate embedding vector for input text.
        
        Args:
            text: Input text to embed
            
        Returns:
            List of floats representing the embedding vector
            
        Raises:
            ValueError: If text is empty, None, or invalid
            RuntimeError: If model fails to load
        """
        if text is None or (isinstance(text, str) and not text.strip()):
            logger.warning("Attempted to embed None or empty text")
            raise ValueError("Text cannot be None or empty")
        
        if not isinstance(text, str):
            logger.warning(f"Attempted to embed non-string type: {type(text)}")
            raise ValueError("Text must be a string")
        
        model = self._load_model()
        
        try:
            # Encode text and convert numpy array to list
            embedding = model.encode(text, convert_to_numpy=True)
            logger.debug(f"Successfully generated embedding (length: {len(embedding.tolist())})")
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}", exc_info=True)
            raise RuntimeError(f"Failed to generate embedding: {e}") from e
