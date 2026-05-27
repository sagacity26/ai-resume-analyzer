"""Resume data models.

These Pydantic models are the contract between the LLM and the rest of the
system. We pass `model_json_schema()` to the LLM so it knows exactly what
shape to return, and validate every response — if it doesn't validate,
we retry or degrade gracefully.
"""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class BasicInfo(BaseModel):
    name: Optional[str] = Field(default=None, description="候选人姓名")
    phone: Optional[str] = Field(default=None, description="电话，保留原始格式")
    email: Optional[str] = Field(default=None, description="邮箱")
    address: Optional[str] = Field(default=None, description="居住地或所在地")


class JobIntent(BaseModel):
    target_position: Optional[str] = Field(default=None, description="求职意向 / 目标岗位")
    expected_salary: Optional[str] = Field(default=None, description="期望薪资，原文")


class EducationItem(BaseModel):
    school: Optional[str] = None
    degree: Optional[str] = Field(default=None, description="学历，例如 学士/硕士/博士")
    major: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class WorkExperienceItem(BaseModel):
    company: Optional[str] = None
    title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = Field(
        default=None, description="职责与业绩，保留原文要点"
    )


class ProjectItem(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None
    tech_stack: List[str] = Field(default_factory=list)


class Background(BaseModel):
    years_of_experience: Optional[float] = Field(
        default=None,
        description="累计工作年限，浮点数。无工作经历则为 0",
    )
    education: List[EducationItem] = Field(default_factory=list)
    work_experiences: List[WorkExperienceItem] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)


class ResumeData(BaseModel):
    """Structured resume data extracted by the LLM."""

    basic_info: BasicInfo = Field(default_factory=BasicInfo)
    job_intent: JobIntent = Field(default_factory=JobIntent)
    background: Background = Field(default_factory=Background)
    skills: List[str] = Field(
        default_factory=list,
        description="技能关键词列表，已规范化（例如 Python, Kubernetes, React）",
    )
    summary: Optional[str] = Field(
        default=None, description="50 字以内的整体画像，由 LLM 概括"
    )


class ResumeUploadResponse(BaseModel):
    """Response returned by POST /api/v1/resume/upload."""

    resume_id: str = Field(description="基于文件内容 sha256 的稳定 ID，可作为缓存键")
    cached: bool = Field(description="是否命中缓存")
    raw_text_length: int
    page_count: int
    data: ResumeData
