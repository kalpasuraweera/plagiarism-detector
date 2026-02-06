"""
Fingerprinting module using MinHash and Winnowing.
"""

import logging
from datasketch import MinHash, MinHashLSH

logger = logging.getLogger(__name__)


def get_shingles(text: str, shingle_size: int = 5) -> set[str]:
    """
    Generate k-gram shingles from text.

    Args:
        text: Text to shingle.
        shingle_size: Size of each shingle (k-gram).

    Returns:
        Set of unique shingles.

    Raises:
        ValueError: If shingle_size <= 0.
    """
    if shingle_size <= 0:
        raise ValueError("shingle_size must be > 0")

    shingles: set[str] = set()

    if len(text) < shingle_size:
        logger.warning(f"Text length {len(text)} < shingle_size {shingle_size}")
        return {text}

    for i in range(len(text) - shingle_size + 1):
        shingle = text[i : i + shingle_size]
        shingles.add(shingle)

    return shingles


def compute_minhash(
    text: str,
    shingle_size: int = 5,
    num_perm: int = 128,
) -> MinHash:
    """
    Compute MinHash signature for text.

    Args:
        text: Text to fingerprint.
        shingle_size: Size of k-grams.
        num_perm: Number of hash permutations.

    Returns:
        MinHash object.

    Raises:
        ValueError: If num_perm is invalid.
    """
    if num_perm <= 0:
        raise ValueError("num_perm must be > 0")

    minhash = MinHash(num_perm=num_perm)
    shingles = get_shingles(text, shingle_size)

    for shingle in shingles:
        minhash.update(shingle.encode("utf-8"))

    return minhash


def minhash_similarity(mh1: MinHash, mh2: MinHash) -> float:
    """
    Compute Jaccard similarity between two MinHash objects.

    Args:
        mh1: First MinHash object.
        mh2: Second MinHash object.

    Returns:
        Jaccard similarity score in [0.0, 1.0].
    """
    try:
        similarity = mh1.jaccard(mh2)
        # Clamp to [0, 1] to handle floating-point errors
        return max(0.0, min(1.0, similarity))
    except Exception as e:
        logger.error(f"Failed to compute MinHash similarity: {e}")
        return 0.0


class FingerprintIndex:
    """
    Index for fast MinHash lookups.

    Uses LSH (Locality-Sensitive Hashing) for approximate nearest neighbor search.
    """

    def __init__(self, num_perm: int = 128, threshold: float = 0.5):
        """
        Initialize fingerprint index.

        Args:
            num_perm: Number of hash permutations.
            threshold: LSH similarity threshold.
        """
        self.num_perm = num_perm
        self.threshold = threshold
        self.lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
        self.fingerprints: dict[str, MinHash] = {}
        self.labels: dict[str, str] = {}  # Map hash -> label

    def index(self, label: str, minhash: MinHash) -> None:
        """
        Add MinHash to index.

        Args:
            label: Identifier for this fingerprint.
            minhash: MinHash object.
        """
        hash_key = f"fp_{len(self.fingerprints)}"
        self.lsh.insert(hash_key, minhash)
        self.fingerprints[hash_key] = minhash
        self.labels[hash_key] = label

    def query(self, minhash: MinHash) -> list[tuple[str, float]]:
        """
        Query index for similar fingerprints.

        Returns matches with their labels and similarity scores.

        Args:
            minhash: Query MinHash object.

        Returns:
            List of (label, similarity) tuples, sorted by similarity descending.
        """
        candidate_keys = self.lsh.query(minhash)
        results: list[tuple[str, float]] = []

        for key in candidate_keys:
            if key in self.fingerprints:
                label = self.labels.get(key, key)
                sim = minhash_similarity(minhash, self.fingerprints[key])
                results.append((label, sim))

        # Sort by similarity descending
        results.sort(key=lambda x: x[1], reverse=True)
        return results
