"""Job description schemas."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class JobRequirements(BaseModel):
    """Structured representation of a job description, produced by the LLM."""

    title: Optional[str] = Field(default=None, description="岗位名称")
    required_skills: List[str] = Field(
        default_factory=list, description="硬性要求的技能关键词"
    )
    preferred_skills: List[str] = Field(
        default_factory=list, description="加分技能关键词"
    )
    min_years_experience: Optional[float] = Field(
        default=None, description="最低工作年限要求"
    )
    min_education: Optional[str] = Field(
        default=None, description="最低学历要求，例如 学士/硕士"
    )
    responsibilities: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(
        default_factory=list,
        description="从 JD 提炼的其他关键词（行业、领域、工具等）",
    )
