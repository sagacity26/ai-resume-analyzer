"""Resume upload + parsing endpoint."""
from __future__ import annotations

import logging

from fastapi import APIRouter, File, UploadFile

from app.config import get_settings
from app.core.exceptions import BadRequestError
from app.schemas.resume import ResumeData, ResumeUploadResponse
from app.services.cache import get_cache
from app.services.pdf_parser import parse_pdf
from app.services.resume_extractor import extract_resume
from app.utils.hashing import resume_cache_key, sha256_bytes

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/resume/upload",
    response_model=ResumeUploadResponse,
    summary="Upload a PDF resume; returns parsed + LLM-structured data",
)
async def upload_resume(file: UploadFile = File(...)) -> ResumeUploadResponse:
    settings = get_settings()

    # --- 1. Validate ---
    if file.content_type not in {"application/pdf", "application/octet-stream"}:
        raise BadRequestError(
            f"Unsupported content type: {file.content_type}. Only PDF is accepted."
        )
    if not (file.filename or "").lower().endswith(".pdf"):
        raise BadRequestError("File must have a .pdf extension")

    data = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) == 0:
        raise BadRequestError("Empty file")
    if len(data) > max_bytes:
        raise BadRequestError(
            f"File too large ({len(data)} bytes); max is {settings.max_upload_mb} MB"
        )

    # --- 2. Cache lookup ---
    resume_id = sha256_bytes(data)
    cache = get_cache()
    cached = cache.get_json(resume_cache_key(resume_id))
    if cached:
        logger.info("Resume cache hit: %s", resume_id[:12])
        resume_data = ResumeData.model_validate(cached["data"])
        return ResumeUploadResponse(
            resume_id=resume_id,
            cached=True,
            raw_text_length=cached.get("raw_text_length", 0),
            page_count=cached.get("page_count", 0),
            data=resume_data,
        )

    # --- 3. Parse PDF ---
    parsed = parse_pdf(data)
    logger.info(
        "PDF parsed: %d pages, %d chars (extractor=%s)",
        parsed.page_count,
        len(parsed.text),
        parsed.extractor,
    )

    # --- 4. LLM extraction ---
    resume_data = extract_resume(parsed.text)

    # --- 5. Cache and respond ---
    cache.set_json(
        resume_cache_key(resume_id),
        {
            "data": resume_data.model_dump(),
            "raw_text_length": len(parsed.text),
            "page_count": parsed.page_count,
        },
    )

    return ResumeUploadResponse(
        resume_id=resume_id,
        cached=False,
        raw_text_length=len(parsed.text),
        page_count=parsed.page_count,
        data=resume_data,
    )
