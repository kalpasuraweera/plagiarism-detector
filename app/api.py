"""
FastAPI router for plagiarism detection endpoints.
"""

import logging
import sys
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import (
    TARGET_PDF_DIR,
    SOURCES_PDF_DIR,
    REPORTS_DIR,
    CHUNK_SIZE_TOKENS,
    CHUNK_OVERLAP_TOKENS,
    SHINGLE_SIZE,
    MINHASH_NUM_PERM,
    EMBEDDING_MODEL_NAME,
    MINHASH_WEIGHT,
    EMBEDDING_WEIGHT,
    SIMILARITY_THRESHOLD,
)
from core.scoring import PlagiarismScorer
from core.report import generate_reports

logger = logging.getLogger(__name__)
router = APIRouter()

# Global plagiarism scorer instance
plagiarism_scorer: Optional[PlagiarismScorer] = None


class PlagiarismRequest(BaseModel):
    """Request model for plagiarism check."""

    target_filename: str
    similarity_threshold: float = SIMILARITY_THRESHOLD


class StatusResponse(BaseModel):
    """Response for status endpoints."""

    status: str
    message: str


async def initialize_scorer() -> PlagiarismScorer:
    """Initialize or return existing PlagiarismScorer."""
    global plagiarism_scorer

    if plagiarism_scorer is None:
        logger.info("Initializing PlagiarismScorer...")
        plagiarism_scorer = PlagiarismScorer(
            embedding_model_name=EMBEDDING_MODEL_NAME,
            shingle_size=SHINGLE_SIZE,
            minhash_num_perm=MINHASH_NUM_PERM,
            chunk_size=CHUNK_SIZE_TOKENS,
            chunk_overlap=CHUNK_OVERLAP_TOKENS,
            minhash_weight=MINHASH_WEIGHT,
            embedding_weight=EMBEDDING_WEIGHT,
            similarity_threshold=SIMILARITY_THRESHOLD,
        )

    return plagiarism_scorer


@router.post("/initialize")
async def initialize() -> StatusResponse:
    """Initialize the plagiarism detector (loads models)."""
    try:
        await initialize_scorer()
        return StatusResponse(
            status="success",
            message="Plagiarism detector initialized successfully",
        )
    except Exception as e:
        logger.error(f"Initialization failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload-target")
async def upload_target(file: UploadFile = File(...)) -> StatusResponse:
    """Upload target PDF for plagiarism check."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    try:
        # Save uploaded file
        file_path = TARGET_PDF_DIR / file.filename
        with open(file_path, "wb") as f:
            f.write(await file.read())

        logger.info(f"Target PDF uploaded: {file.filename}")
        return StatusResponse(
            status="success",
            message=f"Target PDF '{file.filename}' uploaded successfully",
        )
    except Exception as e:
        logger.error(f"Failed to upload target PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload-source")
async def upload_source(file: UploadFile = File(...)) -> StatusResponse:
    """Upload source PDF for comparison."""
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    try:
        # Save uploaded file
        file_path = SOURCES_PDF_DIR / file.filename
        with open(file_path, "wb") as f:
            f.write(await file.read())

        logger.info(f"Source PDF uploaded: {file.filename}")

        # Index the source
        scorer = await initialize_scorer()
        scorer.index_source(file_path)

        return StatusResponse(
            status="success",
            message=f"Source PDF '{file.filename}' uploaded and indexed successfully",
        )
    except Exception as e:
        logger.error(f"Failed to upload source PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/check")
async def check_plagiarism(request: PlagiarismRequest) -> JSONResponse:
    """Check target PDF for plagiarism against indexed sources."""
    try:
        # Check if target file exists
        target_path = TARGET_PDF_DIR / request.target_filename
        if not target_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Target PDF '{request.target_filename}' not found",
            )

        # Check if any sources are indexed
        scorer = await initialize_scorer()
        if scorer.faiss_index.get_index_size() == 0:
            raise HTTPException(
                status_code=400,
                detail="No source PDFs indexed. Upload source PDFs first.",
            )

        # Compute plagiarism score
        logger.info(f"Computing plagiarism score for {request.target_filename}")
        plagiarism_data = scorer.compute_plagiarism_score(target_path)

        # Generate reports
        json_file, html_file = generate_reports(
            plagiarism_data,
            REPORTS_DIR,
            request.target_filename,
        )

        return JSONResponse({
            "status": "success",
            "data": plagiarism_data,
            "report_json": str(json_file),
            "report_html": str(html_file),
        })

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Plagiarism check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/report/json/{filename}")
async def get_json_report(filename: str) -> FileResponse:
    """Download JSON plagiarism report."""
    report_path = REPORTS_DIR / filename
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report not found")

    return FileResponse(report_path, media_type="application/json")


@router.get("/report/html/{filename}")
async def get_html_report(filename: str) -> FileResponse:
    """Download HTML plagiarism report."""
    report_path = REPORTS_DIR / filename
    if not report_path.exists():
        raise HTTPException(status_code=404, detail="Report not found")

    return FileResponse(report_path, media_type="text/html")


@router.get("/status")
async def get_status() -> JSONResponse:
    """Get current status of the system."""
    scorer = plagiarism_scorer

    if scorer is None:
        return JSONResponse({
            "status": "not_initialized",
            "faiss_index_size": 0,
            "target_chunks": 0,
            "sources_indexed": 0,
        })

    return JSONResponse({
        "status": "ready",
        "faiss_index_size": scorer.faiss_index.get_index_size(),
        "target_chunks": len(scorer.target_chunks),
        "sources_indexed": len(scorer.source_metadata),
    })


@router.delete("/reset")
async def reset_system() -> StatusResponse:
    """Reset the system (clear all data and indexes)."""
    global plagiarism_scorer

    try:
        plagiarism_scorer = None
        logger.info("System reset: cleared all indexes and data")
        return StatusResponse(
            status="success",
            message="System reset successfully",
        )
    except Exception as e:
        logger.error(f"Reset failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
