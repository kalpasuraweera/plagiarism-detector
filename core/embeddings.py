"""
Embedding module using Sentence Transformers and FAISS.
"""

import logging
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingModel:
    """
    Wrapper for Sentence Transformers embedding model.
    """

    def __init__(self, model_name: str = "sentence-transformers/all-mpnet-base-v2"):
        """
        Initialize embedding model.

        Downloads and caches model from Hugging Face.

        Args:
            model_name: Name of the sentence-transformers model.
        """
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.model_name = model_name
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        logger.info(f"Model embedding dimension: {self.embedding_dim}")

    def encode(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """
        Encode texts to embeddings.

        Args:
            texts: List of text strings.
            batch_size: Batch size for processing.

        Returns:
            NumPy array of shape (len(texts), embedding_dim).
        """
        if not texts:
            return np.array([]).reshape(0, self.embedding_dim)

        try:
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                convert_to_numpy=True,
            )
            logger.debug(f"Encoded {len(texts)} texts to embeddings")
            return embeddings
        except Exception as e:
            logger.error(f"Failed to encode texts: {e}")
            raise

    def encode_single(self, text: str) -> np.ndarray:
        """
        Encode single text to embedding.

        Args:
            text: Text to encode.

        Returns:
            NumPy array of shape (embedding_dim,).
        """
        embeddings = self.encode([text], batch_size=1)
        return embeddings[0]


class FAISSIndex:
    """
    FAISS vector index for fast similarity search.

    Uses cosine similarity via normalized inner product.
    """

    def __init__(self, embedding_dim: int = 768, metric: str = "IP"):
        """
        Initialize FAISS index.

        Args:
            embedding_dim: Dimension of embeddings.
            metric: Distance metric ('IP' for inner product / cosine).
        """
        self.embedding_dim = embedding_dim
        self.metric = metric

        # Create flat index (exact search)
        if metric == "IP":
            self.index = faiss.IndexFlatIP(embedding_dim)
        else:
            raise ValueError(f"Unsupported metric: {metric}")

        self.chunk_labels: list[str] = []
        self.source_file: list[str] = []  # Track which source each chunk came from
        logger.info(f"Initialized FAISS index with metric={metric}")

    def add(
        self,
        embeddings: np.ndarray,
        labels: list[str],
        source_file: str,
    ) -> None:
        """
        Add embeddings to index.

        Args:
            embeddings: Array of shape (n, embedding_dim).
            labels: List of labels for each embedding.
            source_file: Source PDF filename.

        Raises:
            ValueError: If embedding dimension mismatch.
        """
        if embeddings.shape[1] != self.embedding_dim:
            raise ValueError(
                f"Embedding dimension {embeddings.shape[1]} != "
                f"index dimension {self.embedding_dim}"
            )

        if len(embeddings) != len(labels):
            raise ValueError(
                f"Number of embeddings {len(embeddings)} != "
                f"number of labels {len(labels)}"
            )

        # Normalize embeddings for cosine similarity
        embeddings = embeddings / (np.linalg.norm(embeddings, axis=1, keepdims=True) + 1e-8)

        self.index.add(embeddings.astype(np.float32))
        self.chunk_labels.extend(labels)
        self.source_file.extend([source_file] * len(labels))

        logger.debug(
            f"Added {len(embeddings)} embeddings from {source_file}, "
            f"total index size: {self.index.ntotal}"
        )

    def search(self, query_embedding: np.ndarray, k: int = 10) -> list[tuple[str, float]]:
        """
        Search for k nearest neighbors.

        Args:
            query_embedding: Query embedding of shape (embedding_dim,).
            k: Number of results to return.

        Returns:
            List of (label, similarity_score) tuples, sorted by similarity descending.
        """
        if self.index.ntotal == 0:
            logger.warning("FAISS index is empty")
            return []

        # Normalize query
        query_embedding = query_embedding / (np.linalg.norm(query_embedding) + 1e-8)
        query_embedding = query_embedding.reshape(1, -1).astype(np.float32)

        # Search
        distances, indices = self.index.search(query_embedding, min(k, self.index.ntotal))

        # Distances are cosine similarities (after normalization)
        results: list[tuple[str, float]] = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx >= 0:  # FAISS returns -1 for missing results
                label = self.chunk_labels[idx]
                similarity = float(dist)
                results.append((label, similarity))

        return results

    def get_index_size(self) -> int:
        """Get number of vectors in index."""
        return self.index.ntotal
