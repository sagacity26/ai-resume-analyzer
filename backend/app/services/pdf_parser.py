"""PDF text extraction.

Strategy:
  1. Try pdfplumber — best for complex layouts and tables.
  2. If that yields almost nothing (likely a scanned/image PDF or pdfplumber
     stumbled on the encoding), fall back to pypdf.
  3. If both yield <10 useful chars, surface a clean PDFParseError so the
     API can return 422 instead of 500.

We intentionally do *not* ship OCR (paddleocr / tesseract) in this scaffold.
Adding it ~triples the deployment image size and is rarely needed for the
typical software-engineer resume.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import Tuple

import pdfplumber
from pypdf import PdfReader

from app.core.exceptions import PDFParseError
from app.utils.text import clean_text

logger = logging.getLogger(__name__)


@dataclass
class ParsedPDF:
    text: str
    page_count: int
    extractor: str  # 'pdfplumber' or 'pypdf'


def parse_pdf(data: bytes) -> ParsedPDF:
    """Extract cleaned text from a PDF byte stream."""
    if not data:
        raise PDFParseError("Empty file")

    # Magic-number sanity check — PDF files start with %PDF
    if not data.startswith(b"%PDF"):
        raise PDFParseError("Not a valid PDF file (missing %PDF header)")

    text, pages = _try_pdfplumber(data)
    extractor = "pdfplumber"

    if len(text.strip()) < 10:
        logger.info("pdfplumber returned %d chars, falling back to pypdf", len(text))
        text, pages = _try_pypdf(data)
        extractor = "pypdf"

    cleaned = clean_text(text)
    if len(cleaned) < 10:
        raise PDFParseError(
            "Failed to extract meaningful text. The PDF may be a scanned image; "
            "OCR is not enabled in this build."
        )

    return ParsedPDF(text=cleaned, page_count=pages, extractor=extractor)


def _try_pdfplumber(data: bytes) -> Tuple[str, int]:
    chunks = []
    pages = 0
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = len(pdf.pages)
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text:
                    chunks.append(page_text)
    except Exception as exc:  # noqa: BLE001 — third-party parser, broad catch is correct
        logger.warning("pdfplumber failed: %s", exc)
        return "", 0
    return "\n\n".join(chunks), pages


def _try_pypdf(data: bytes) -> Tuple[str, int]:
    chunks = []
    pages = 0
    try:
        reader = PdfReader(io.BytesIO(data))
        pages = len(reader.pages)
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
    except Exception as exc:  # noqa: BLE001
        logger.warning("pypdf failed: %s", exc)
        return "", 0
    return "\n\n".join(chunks), pages
