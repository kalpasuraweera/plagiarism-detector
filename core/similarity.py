"""
Similarity computation module combining MinHash and embeddings.
"""

import logging
import numpy as np
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SimilarityMatch:
    """
    Represents a chunk match between target and source.
    """

    target_chunk: str
    source_chunk: str
    source_file: str
    minhash_score: float
    embedding_score: float
    hybrid_score: float


class HybridSimilarityComputer:
    """
    Computes hybrid similarity combining MinHash and embedding scores.
    """

    def __init__(
        self,
        minhash_weight: float = 0.4,
        embedding_weight: float = 0.6,
    ):
        """
        Initialize similarity computer.

        Args:
            minhash_weight: Weight for MinHash score.
            embedding_weight: Weight for embedding score.

        Raises:
            ValueError: If weights don't sum to 1.0.
        """
        total_weight = minhash_weight + embedding_weight
        if not np.isclose(total_weight, 1.0, atol=1e-6):
            raise ValueError(f"Weights must sum to 1.0, got {total_weight}")

        self.minhash_weight = minhash_weight
        self.embedding_weight = embedding_weight

    def compute_hybrid_score(
        self,
        minhash_score: float,
        embedding_score: float,
    ) -> float:
        """
        Compute weighted hybrid similarity score.

        Args:
            minhash_score: MinHash Jaccard similarity [0, 1].
            embedding_score: Embedding cosine similarity [0, 1].

        Returns:
            Hybrid score: weight1*s1 + weight2*s2.
        """
        # Clamp scores to [0, 1]
        minhash_score = max(0.0, min(1.0, minhash_score))
        embedding_score = max(0.0, min(1.0, embedding_score))

        hybrid = (
            self.minhash_weight * minhash_score
            + self.embedding_weight * embedding_score
        )

        return hybrid

    def aggregate_chunk_scores(
        self,
        matches: list[SimilarityMatch],
        aggregation: str = "max",
    ) -> float:
        """
        Aggregate multiple chunk matching scores into single document score.

        Args:
            matches: List of chunk matches.
            aggregation: Aggregation method ('max', 'mean', 'weighted_mean').

        Returns:
            Aggregated similarity score [0, 1].

        Raises:
            ValueError: If aggregation method unknown.
        """
        if not matches:
            return 0.0

        scores = [m.hybrid_score for m in matches]

        if aggregation == "max":
            return max(scores)
        elif aggregation == "mean":
            return np.mean(scores)
        elif aggregation == "weighted_mean":
            # Weight by how "confident" each match is
            # Matches with high scores contribute more
            weights = np.array(scores)
            weighted_mean = np.average(scores, weights=weights)
            return weighted_mean
        else:
            raise ValueError(f"Unknown aggregation method: {aggregation}")


def compute_plagiarism_percentage(
    similarity_score: float,
    threshold: float = 0.5,
) -> float:
    """
    Convert similarity score to plagiarism percentage.

    Args:
        similarity_score: Hybrid similarity score [0, 1].
        threshold: Score threshold below which percentage is 0.

    Returns:
        Plagiarism percentage [0, 100].
    """
    if similarity_score < threshold:
        return 0.0

    # Linear mapping from threshold to 1.0 -> 0 to 100
    pct = ((similarity_score - threshold) / (1.0 - threshold)) * 100
    return min(100.0, max(0.0, pct))
