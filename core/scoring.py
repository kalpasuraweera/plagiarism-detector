"""
Scoring module that orchestrates the plagiarism detection pipeline.
"""

import logging
from pathlib import Path
from typing import Optional

from core.pdf_extractor import extract_and_normalize
from core.chunker import chunk_text
from core.fingerprint import compute_minhash, FingerprintIndex, minhash_similarity
from core.embeddings import EmbeddingModel, FAISSIndex
from core.similarity import (
    HybridSimilarityComputer,
    SimilarityMatch,
    compute_plagiarism_percentage,
)

logger = logging.getLogger(__name__)


class PlagiarismScorer:
    """
    Main orchestrator for plagiarism detection.

    Coordinates fingerprinting, embeddings, and similarity computation.
    """

    def __init__(
        self,
        embedding_model_name: str = "sentence-transformers/all-mpnet-base-v2",
        shingle_size: int = 5,
        minhash_num_perm: int = 128,
        chunk_size: int = 300,
        chunk_overlap: int = 50,
        minhash_weight: float = 0.4,
        embedding_weight: float = 0.6,
        similarity_threshold: float = 0.5,
    ):
        """
        Initialize plagiarism scorer.

        Args:
            embedding_model_name: Sentence transformers model name.
            shingle_size: K-gram size for MinHash.
            minhash_num_perm: Number of MinHash permutations.
            chunk_size: Number of tokens per chunk.
            chunk_overlap: Token overlap between chunks.
            minhash_weight: Weight for MinHash score.
            embedding_weight: Weight for embedding score.
            similarity_threshold: Min score to flag plagiarism.
        """
        self.embedding_model = EmbeddingModel(embedding_model_name)
        self.shingle_size = shingle_size
        self.minhash_num_perm = minhash_num_perm
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.similarity_threshold = similarity_threshold

        self.fingerprint_index = FingerprintIndex(
            num_perm=minhash_num_perm,
            threshold=similarity_threshold,
        )
        self.faiss_index = FAISSIndex(
            embedding_dim=self.embedding_model.embedding_dim,
            metric="IP",
        )
        self.hybrid_computer = HybridSimilarityComputer(
            minhash_weight=minhash_weight,
            embedding_weight=embedding_weight,
        )

        self.target_chunks: list[str] = []
        self.source_metadata: dict[str, dict] = {}  # Track source file info

    def index_source(self, source_pdf: str | Path) -> None:
        """
        Extract, chunk, and index a source PDF.

        Args:
            source_pdf: Path to source PDF file.
        """
        source_pdf = Path(source_pdf)
        logger.info(f"Indexing source: {source_pdf.name}")

        try:
            # Extract and normalize
            text = extract_and_normalize(source_pdf)

            # Chunk
            chunks = chunk_text(text, self.chunk_size, self.chunk_overlap)

            # Fingerprint each chunk
            fingerprints = [
                compute_minhash(
                    chunk,
                    self.shingle_size,
                    self.minhash_num_perm,
                )
                for chunk in chunks
            ]

            # Add to fingerprint index
            for i, fp in enumerate(fingerprints):
                label = f"{source_pdf.name}|chunk_{i}"
                self.fingerprint_index.index(label, fp)

            # Generate embeddings
            embeddings = self.embedding_model.encode(chunks)

            # Add to FAISS index
            labels = [f"{source_pdf.name}|chunk_{i}" for i in range(len(chunks))]
            self.faiss_index.add(embeddings, labels, source_pdf.name)

            # Store metadata
            self.source_metadata[source_pdf.name] = {
                "path": str(source_pdf),
                "num_chunks": len(chunks),
            }

            logger.info(
                f"Indexed {source_pdf.name}: {len(chunks)} chunks, "
                f"total FAISS size: {self.faiss_index.get_index_size()}"
            )

        except Exception as e:
            logger.error(f"Failed to index source {source_pdf}: {e}")
            raise

    def compute_plagiarism_score(self, target_pdf: str | Path) -> dict:
        """
        Compute plagiarism scores for target PDF against indexed sources.

        Args:
            target_pdf: Path to target PDF to check.

        Returns:
            Dictionary with overall similarity and per-source results.
        """
        target_pdf = Path(target_pdf)
        logger.info(f"Computing plagiarism score for: {target_pdf.name}")

        try:
            # Extract and normalize target
            text = extract_and_normalize(target_pdf)

            # Chunk target
            self.target_chunks = chunk_text(text, self.chunk_size, self.chunk_overlap)
            logger.info(f"Target has {len(self.target_chunks)} chunks")

            # Compute fingerprints for target chunks
            target_fingerprints = [
                compute_minhash(
                    chunk,
                    self.shingle_size,
                    self.minhash_num_perm,
                )
                for chunk in self.target_chunks
            ]

            # Generate embeddings for target chunks
            target_embeddings = self.embedding_model.encode(self.target_chunks)

            # Collect all matches
            all_matches: list[SimilarityMatch] = []
            source_matches: dict[str, list[SimilarityMatch]] = {}

            for idx, (target_chunk, fp, embedding) in enumerate(
                zip(self.target_chunks, target_fingerprints, target_embeddings)
            ):
                # Query fingerprint index
                fp_results = self.fingerprint_index.query(fp)

                # Query FAISS index
                embedding_results = self.faiss_index.search(embedding, k=5)

                # Combine results
                for source_chunk_label, minhash_score in fp_results:
                    # Find matching embedding score
                    embedding_score = 0.0
                    for eb_label, eb_score in embedding_results:
                        if eb_label == source_chunk_label:
                            embedding_score = eb_score
                            break

                    # Compute hybrid score
                    hybrid_score = self.hybrid_computer.compute_hybrid_score(
                        minhash_score,
                        embedding_score,
                    )

                    # Extract source filename from label
                    source_file = source_chunk_label.split("|")[0]

                    match = SimilarityMatch(
                        target_chunk=target_chunk,
                        source_chunk=source_chunk_label,
                        source_file=source_file,
                        minhash_score=minhash_score,
                        embedding_score=embedding_score,
                        hybrid_score=hybrid_score,
                    )

                    all_matches.append(match)

                    if source_file not in source_matches:
                        source_matches[source_file] = []
                    source_matches[source_file].append(match)

            # Aggregate scores per source
            source_scores: list[dict] = []
            for source_file in sorted(source_matches.keys()):
                matches = source_matches[source_file]
                agg_score = self.hybrid_computer.aggregate_chunk_scores(
                    matches,
                    aggregation="max",
                )
                plagiarism_pct = compute_plagiarism_percentage(
                    agg_score,
                    self.similarity_threshold,
                )

                source_scores.append({
                    "file": source_file,
                    "similarity_score": agg_score,
                    "plagiarism_percentage": plagiarism_pct,
                    "num_matches": len(matches),
                    "matches": [
                        {
                            "source_chunk": m.source_chunk,
                            "minhash_score": m.minhash_score,
                            "embedding_score": m.embedding_score,
                            "hybrid_score": m.hybrid_score,
                        }
                        for m in matches[:5]  # Top 5 matches per source
                    ],
                })

            # Compute overall similarity
            if all_matches:
                overall_similarity = self.hybrid_computer.aggregate_chunk_scores(
                    all_matches,
                    aggregation="max",
                )
            else:
                overall_similarity = 0.0

            overall_plagiarism_pct = compute_plagiarism_percentage(
                overall_similarity,
                self.similarity_threshold,
            )

            result = {
                "target_file": target_pdf.name,
                "overall_similarity_score": overall_similarity,
                "overall_plagiarism_percentage": overall_plagiarism_pct,
                "num_chunks": len(self.target_chunks),
                "sources": source_scores,
            }

            logger.info(
                f"Plagiarism check complete. "
                f"Overall similarity: {overall_similarity:.4f}, "
                f"Plagiarism: {overall_plagiarism_pct:.2f}%"
            )

            return result

        except Exception as e:
            logger.error(f"Failed to compute plagiarism score: {e}")
            raise
