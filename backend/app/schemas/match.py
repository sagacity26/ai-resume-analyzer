"""Match request / response schemas."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.job import JobRequirements
from app.schemas.resume import ResumeData


class MatchRequest(BaseModel):
    """Request body for POST /api/v1/match.

    Either `resume_id` (already-parsed resume in cache) or `resume_data`
    (inline) must be provided.
    """

    job_description: str = Field(min_length=10, description="岗位 JD 原文")
    resume_id: Optional[str] = Field(default=None)
    resume_data: Optional[ResumeData] = Field(default=None)


class ScoreBreakdown(BaseModel):
    skill_match: float = Field(ge=0, le=100, description="技能匹配率 0-100")
    experience_match: float = Field(ge=0, le=100, description="经验相关性 0-100")
    education_match: float = Field(ge=0, le=100, description="学历匹配 0-100")
    keyword_overlap: float = Field(ge=0, le=100, description="JD 关键词覆盖率 0-100")
    llm_qualitative: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="LLM 给出的整体匹配分（加分项），None 表示未启用",
    )


class MatchResponse(BaseModel):
    resume_id: Optional[str] = None
    cached: bool = False

    total_score: float = Field(ge=0, le=100, description="综合匹配度 0-100")
    grade: str = Field(description="A / B / C / D 评级")

    breakdown: ScoreBreakdown
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)

    job_requirements: JobRequirements
    explanation: str = Field(description="自然语言解释，告诉招聘者为什么是这个分")
