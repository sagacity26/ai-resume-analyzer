"""Domain exceptions.

Using a small hierarchy keeps the API surface predictable: every
`AppError` becomes a JSON response with `code`, `message`, and HTTP status,
handled centrally in `main.py`.
"""
from __future__ import annotations

from typing import Any, Optional


class AppError(Exception):
    """Base class for all expected application errors."""

    code: str = "app_error"
    status_code: int = 500

    def __init__(self, message: str, detail: Optional[Any] = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail


class BadRequestError(AppError):
    code = "bad_request"
    status_code = 400


class PDFParseError(AppError):
    code = "pdf_parse_error"
    status_code = 422


class LLMError(AppError):
    code = "llm_error"
    status_code = 502


class CacheError(AppError):
    code = "cache_error"
    status_code = 500
