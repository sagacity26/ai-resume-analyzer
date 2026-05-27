"""Smoke tests: schema validity + deterministic matcher math.

These don't touch the LLM. Run with: `pytest -q backend/tests`.
"""
from __future__ import annotations

from app.schemas.job import JobRequirements
from app.schemas.resume import (
    Background,
    EducationItem,
    ResumeData,
    WorkExperienceItem,
)
from app.services.matcher import match
from app.utils.hashing import sha256_bytes, sha256_text
from app.utils.text import clean_text, normalize_skill


def test_clean_text_collapses_whitespace():
    raw = "  Hello\u3000\u3000world  \n\n\n\nGoodbye  "
    assert clean_text(raw) == "Hello world\n\nGoodbye"


def test_normalize_skill_lowers_and_trims():
    assert normalize_skill("  Python ") == "python"


def test_sha256_helpers_are_stable():
    assert sha256_bytes(b"hello") == sha256_bytes(b"hello")
    assert sha256_text("hi") == sha256_text("hi")
    assert sha256_bytes(b"a") != sha256_bytes(b"b")


def test_matcher_perfect_alignment_scores_high():
    resume = ResumeData(
        skills=["Python", "Kubernetes", "PostgreSQL"],
        background=Background(
            years_of_experience=5.0,
            education=[EducationItem(degree="硕士")],
            work_experiences=[WorkExperienceItem(company="Acme", title="SWE")],
        ),
    )
    jd = JobRequirements(
        required_skills=["Python", "Kubernetes"],
        min_years_experience=3,
        min_education="学士",
        keywords=["Python", "Kubernetes"],
    )
    result = match(resume, jd, use_llm=False)
    assert result.total_score >= 90
    assert result.grade == "A"
    assert set(result.matched_skills) >= {"Python", "Kubernetes"}
    assert result.missing_skills == []


def test_matcher_missing_skills_lowers_score():
    resume = ResumeData(
        skills=["Python"],
        background=Background(years_of_experience=1.0),
    )
    jd = JobRequirements(
        required_skills=["Python", "Go", "Rust"],
        min_years_experience=5,
    )
    result = match(resume, jd, use_llm=False)
    assert result.total_score < 60
    assert "Go" in result.missing_skills
    assert "Rust" in result.missing_skills


def test_matcher_handles_empty_jd_requirements():
    resume = ResumeData(skills=["Python"])
    jd = JobRequirements()
    result = match(resume, jd, use_llm=False)
    assert 0 <= result.total_score <= 100
    assert result.grade in {"A", "B", "C", "D"}
