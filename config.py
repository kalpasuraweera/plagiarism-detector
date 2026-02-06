"""
Configuration module for plagiarism detection system.
"""

from pathlib import Path

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
TARGET_PDF_DIR = DATA_DIR / "target"
SOURCES_PDF_DIR = DATA_DIR / "sources"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Ensure directories exist
TARGET_PDF_DIR.mkdir(parents=True, exist_ok=True)
SOURCES_PDF_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

# Text chunking configuration
CHUNK_SIZE_TOKENS: int = 300
CHUNK_OVERLAP_TOKENS: int = 50

# Fingerprinting configuration
SHINGLE_SIZE: int = 5
MINHASH_NUM_PERM: int = 128

# Embedding configuration
EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-mpnet-base-v2"
EMBEDDING_BATCH_SIZE: int = 32

# Similarity scoring configuration
MINHASH_WEIGHT: float = 0.4
EMBEDDING_WEIGHT: float = 0.6
SIMILARITY_THRESHOLD: float = 0.5

# FAISS configuration
FAISS_INDEX_TYPE: str = "Flat"  # Flat index for cosine similarity
FAISS_METRIC_TYPE: str = "IP"  # Inner Product for cosine similarity with normalized vectors

# FastAPI configuration
API_HOST: str = "0.0.0.0"
API_PORT: int = 8000
API_RELOAD: bool = True

# Logging configuration
LOG_LEVEL: str = "INFO"

# Report configuration
HTML_TEMPLATE_NAME: str = "report_template.html"
JSON_REPORT_SUFFIX: str = "_plagiarism_report.json"
HTML_REPORT_SUFFIX: str = "_plagiarism_report.html"
