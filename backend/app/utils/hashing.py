"""Content hashing for stable cache keys."""
from __future__ import annotations

import hashlib


def sha256_bytes(data: bytes) -> str:
    """Return hex sha256 of raw bytes (used to ID an uploaded PDF)."""
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    """Return hex sha256 of a string (used to ID a normalized JD)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def match_cache_key(resume_id: str, jd_text: str) -> str:
    """Stable cache key for a (resume, job description) match result."""
    return f"match:{resume_id}:{sha256_text(jd_text.strip())[:16]}"


def resume_cache_key(resume_id: str) -> str:
    return f"resume:{resume_id}"
