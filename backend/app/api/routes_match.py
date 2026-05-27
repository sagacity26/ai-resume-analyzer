"""Resume-vs-JD match scoring endpoint."""
from __future__ import annotations

import logging

from fastapi import APIRouter

from app.config import get_settings
from app.core.exceptions import BadRequestError
from app.schemas.match import MatchRequest, MatchResponse
from app.schemas.resume import ResumeData
from app.services.cache import get_cache
from app.services.jd_analyzer import analyze_jd
from app.services.matcher import match as do_match
from app.utils.hashing import match_cache_key, resume_cache_key

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/match",
    response_model=MatchResponse,
    summary="Score a resume against a job description",
)
def match_endpoint(body: MatchRequest) -> MatchResponse:
    # --- 1. Resolve resume data: either from cache by id, or inline ---
    cache = get_cache()
    resume_id = body.resume_id

    if body.resume_data is not None:
        resume = body.resume_data
    elif resume_id:
        cached = cache.get_json(resume_cache_key(resume_id))
        if not cached:
            raise BadRequestError(
                f"resume_id {resume_id} not found in cache; upload the resume first."
            )
        resume = ResumeData.model_validate(cached["data"])
    else:
        raise BadRequestError("Provide either `resume_id` or `resume_data`")

    # --- 2. Check match-level cache (resume × jd) ---
    if resume_id:
        mkey = match_cache_key(resume_id, body.job_description)
        cached_match = cache.get_json(mkey)
        if cached_match:
            logger.info("Match cache hit for %s", mkey)
            resp = MatchResponse.model_validate(cached_match)
            resp.cached = True
            return resp

    # --- 3. Analyze JD + score ---
    jd = analyze_jd(body.job_description)
    settings = get_settings()
    response = do_match(resume, jd, use_llm=bool(settings.dashscope_api_key))
    response.resume_id = resume_id

    # --- 4. Cache match result ---
    if resume_id:
        cache.set_json(match_cache_key(resume_id, body.job_description), response)

    return response
