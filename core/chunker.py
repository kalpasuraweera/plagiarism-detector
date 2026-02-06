"""
Text chunking module with sliding window approach.
"""

import logging
from typing import Iterator

logger = logging.getLogger(__name__)


def tokenize(text: str) -> list[str]:
    """
    Simple tokenizer that splits on whitespace.

    Args:
        text: Text to tokenize.

    Returns:
        List of tokens.
    """
    tokens = text.split()
    return tokens


def chunk_text(
    text: str,
    window: int = 300,
    overlap: int = 50,
) -> list[str]:
    """
    Sliding window chunking.

    Splits text into chunks of `window` tokens with `overlap` token overlap
    between consecutive chunks.

    Args:
        text: Text to chunk.
        window: Number of tokens per chunk.
        overlap: Number of overlapping tokens between chunks.

    Returns:
        List of text chunks.

    Raises:
        ValueError: If window <= 0 or overlap >= window.
    """
    if window <= 0:
        raise ValueError("window must be > 0")
    if overlap >= window:
        raise ValueError("overlap must be < window")

    tokens = tokenize(text)

    if len(tokens) < window:
        logger.warning(f"Text has {len(tokens)} tokens, less than window {window}")
        return [text] if tokens else []

    chunks: list[str] = []
    step = window - overlap

    for i in range(0, len(tokens) - window + 1, step):
        chunk_tokens = tokens[i : i + window]
        chunk_text = " ".join(chunk_tokens)
        chunks.append(chunk_text)

    # Handle remaining tokens if they form a meaningful chunk
    remaining_tokens = tokens[-(len(tokens) % step) :] if len(tokens) % step else []
    if remaining_tokens and len(remaining_tokens) > overlap:
        chunk_text = " ".join(remaining_tokens)
        chunks.append(chunk_text)

    logger.info(f"Chunked text into {len(chunks)} chunks")
    return chunks


def chunk_text_streaming(
    text: str,
    window: int = 300,
    overlap: int = 50,
) -> Iterator[str]:
    """
    Streaming version of sliding window chunking.

    Memory-efficient for large texts.

    Args:
        text: Text to chunk.
        window: Number of tokens per chunk.
        overlap: Number of overlapping tokens between chunks.

    Yields:
        Text chunks one at a time.

    Raises:
        ValueError: If window <= 0 or overlap >= window.
    """
    if window <= 0:
        raise ValueError("window must be > 0")
    if overlap >= window:
        raise ValueError("overlap must be < window")

    tokens = tokenize(text)

    if len(tokens) < window:
        logger.warning(f"Text has {len(tokens)} tokens, less than window {window}")
        if tokens:
            yield " ".join(tokens)
        return

    step = window - overlap

    for i in range(0, len(tokens) - window + 1, step):
        chunk_tokens = tokens[i : i + window]
        yield " ".join(chunk_tokens)

    # Handle remaining tokens
    remaining_tokens = tokens[-(len(tokens) % step) :] if len(tokens) % step else []
    if remaining_tokens and len(remaining_tokens) > overlap:
        yield " ".join(remaining_tokens)
