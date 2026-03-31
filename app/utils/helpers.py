"""
General helper functions used across the application.
"""

import time
import string
import random
import hashlib
from typing import Any, Dict, List
from datetime import datetime
from functools import wraps
from loguru import logger


class Timer:
    """Context manager for timing code blocks."""

    def __init__(self, label: str = ""):
        self.label = label
        self.elapsed_ms: float = 0.0

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
        if self.label:
            logger.debug(f"[Timer] {self.label}: {self.elapsed_ms:.2f}ms")


def generate_room_code(length: int = 8) -> str:
    """Generate a random alphanumeric room code."""
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=length))


def chunk_text(text: str, max_chunk: int = 100) -> List[str]:
    """
    Split text into word-based chunks, respecting max length.
    Used for processing long sentences word-by-word.
    """
    words = text.strip().split()
    chunks: List[str] = []
    current: List[str] = []
    current_len = 0

    for word in words:
        if current_len + len(word) + 1 > max_chunk and current:
            chunks.append(" ".join(current))
            current = []
            current_len = 0
        current.append(word)
        current_len += len(word) + 1

    if current:
        chunks.append(" ".join(current))

    return chunks


def normalize_text(text: str) -> str:
    """Lowercase, strip punctuation, normalize whitespace."""
    text = text.lower().strip()
    text = text.translate(str.maketrans("", "", string.punctuation))
    return " ".join(text.split())


def text_to_words(text: str) -> List[str]:
    """Split text into individual words after normalization."""
    return normalize_text(text).split()


def compute_file_hash(file_path: str, algo: str = "sha256") -> str:
    """Compute hash of a file for deduplication."""
    h = hashlib.new(algo)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def format_timestamp(dt: datetime = None) -> str:
    """ISO-8601 formatted timestamp."""
    dt = dt or datetime.utcnow()
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def safe_json_value(value: Any) -> Any:
    """Convert non-serializable types for JSON output."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, set):
        return list(value)
    return value
