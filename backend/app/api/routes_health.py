"""Health / readiness endpoints."""
from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.services.cache import get_cache

router = APIRouter()


@router.get("/", summary="Service banner")
def root() -> dict:
    return {
        "service": "ai-resume-analyzer",
        "version": "0.1.0",
        "docs": "/docs",
    }


@router.get("/healthz", summary="Liveness probe")
def healthz() -> dict:
    return {"status": "ok"}


@router.get("/readyz", summary="Readiness probe — checks cache and LLM config")
def readyz() -> dict:
    settings = get_settings()
    cache = get_cache()
    return {
        "cache": "enabled" if cache.enabled else "disabled",
        "llm_configured": bool(settings.dashscope_api_key),
        "model": settings.dashscope_model,
    }
