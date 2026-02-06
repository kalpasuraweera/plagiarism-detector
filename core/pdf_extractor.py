"""
PDF text extraction module using PyMuPDF.
"""

import logging
from pathlib import Path
import fitz

logger = logging.getLogger(__name__)


def extract_text_from_pdf(pdf_path: str | Path) -> str:
    """
    Extract raw text from PDF using PyMuPDF.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Extracted text as a single string.

    Raises:
        FileNotFoundError: If PDF file does not exist.
        Exception: If PDF extraction fails.
    """
    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    if not pdf_path.suffix.lower() == ".pdf":
        raise ValueError(f"File is not a PDF: {pdf_path}")

    try:
        doc = fitz.open(pdf_path)
        text = ""

        for page_num in range(doc.page_count):
            page = doc[page_num]
            text += page.get_text()
            text += "\n"  # Add paragraph boundary between pages

        doc.close()
        logger.info(f"Successfully extracted {len(text)} characters from {pdf_path.name}")
        return text

    except Exception as e:
        logger.error(f"Failed to extract text from {pdf_path}: {e}")
        raise


def normalize_text(text: str) -> str:
    """
    Normalize extracted text.

    Performs:
    - Lowercase conversion
    - Extra whitespace removal
    - Preserves paragraph boundaries

    Args:
        text: Raw text to normalize.

    Returns:
        Normalized text.
    """
    # Lowercase
    text = text.lower()

    # Replace multiple spaces with single space
    text = " ".join(text.split())

    # Restore paragraph boundaries (double newline after periods/paragraphs)
    text = text.replace(". ", ".\n\n")

    return text


def extract_and_normalize(pdf_path: str | Path) -> str:
    """
    Extract and normalize text from PDF in one step.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Normalized text.
    """
    raw_text = extract_text_from_pdf(pdf_path)
    normalized = normalize_text(raw_text)
    return normalized
