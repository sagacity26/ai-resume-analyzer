"""FastAPI application entry point.

Run locally:
    uvicorn app.main:app --reload --port 8000

On Aliyun FC the Web Function runtime starts uvicorn with the args declared
in `s.yaml`.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import routes_health, routes_match, routes_resume
from app.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Resume Analyzer",
    description=(
        "Upload a PDF resume, extract structured information with an LLM, "
        "and score it against a job description."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    """Convert domain errors into clean JSON responses."""
    logger.warning("AppError on %s: %s", request.url.path, exc.message)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "message": exc.message, "detail": exc.detail},
    )


@app.exception_handler(Exception)
async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    """Last-resort handler so we never leak stack traces to clients."""
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "message": "Internal server error"},
    )


app.include_router(routes_health.router, tags=["health"])
app.include_router(routes_resume.router, prefix="/api/v1", tags=["resume"])
app.include_router(routes_match.router, prefix="/api/v1", tags=["match"])
