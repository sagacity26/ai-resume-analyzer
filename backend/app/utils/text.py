"""Text normalization utilities for noisy PDF output."""
from __future__ import annotations

import re
import unicodedata

# Characters that pdfplumber sometimes emits for ligatures / control chars
_INVISIBLE = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")
# Repeated whitespace including unicode spaces
_WHITESPACE = re.compile(r"[ \t\u00a0\u3000]+")
# 3+ consecutive newlines -> paragraph break
_MULTI_NEWLINE = re.compile(r"\n{3,}")


def clean_text(raw: str) -> str:
    """Normalize text extracted from a PDF.

    - NFKC unicode normalization (full-width digits → ascii, etc.)
    - Strip zero-width and control chars
    - Collapse runs of whitespace
    - Trim trailing whitespace on each line
    """
    if not raw:
        return ""

    text = unicodedata.normalize("NFKC", raw)
    text = _INVISIBLE.sub("", text)

    # Per-line cleanup
    lines = []
    for line in text.split("\n"):
        line = _WHITESPACE.sub(" ", line).strip()
        lines.append(line)
    text = "\n".join(lines)

    # Collapse paragraph breaks
    text = _MULTI_NEWLINE.sub("\n\n", text)
    return text.strip()


def normalize_skill(skill: str) -> str:
    """Normalize a skill token for comparison (lower, strip, dedupe spaces)."""
    return _WHITESPACE.sub(" ", skill).strip().lower()
