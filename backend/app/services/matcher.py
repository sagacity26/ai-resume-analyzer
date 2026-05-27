"""Resume ↔ JD matcher.

Hybrid scoring approach — deliberately not "just throw it at the LLM":

  - Rule-based dimensions are fast, deterministic, and easy to explain.
  - The LLM adds a qualitative dimension that catches nuance the rules miss
    ("the candidate's projects align with our domain" etc).

This separation also means the API still works (degraded) if the LLM is
unavailable or rate-limited.
"""
from __future__ import annotations

import json
import logging
from typing import List, Set, Tuple

from app.schemas.job import JobRequirements
from app.schemas.match import MatchResponse, ScoreBreakdown
from app.schemas.resume import ResumeData
from app.services.llm_client import get_llm
from app.utils.text import normalize_skill

logger = logging.getLogger(__name__)

# Dimension weights for the deterministic part of the score.
# Tuned for software/tech roles where skills dominate; tweak per industry.
WEIGHTS = {
    "skill": 0.40,
    "experience": 0.25,
    "education": 0.15,
    "keyword": 0.20,
}

# When LLM qualitative score is available, blend it in at this ratio.
LLM_BLEND = 0.30  # final = 0.7 * rule_score + 0.3 * llm_score

EDUCATION_RANK = {
    "不限": 0,
    "大专": 1,
    "学士": 2,
    "本科": 2,
    "硕士": 3,
    "博士": 4,
}


def _education_level(degree_str: str | None) -> int:
    if not degree_str:
        return 0
    for key, rank in EDUCATION_RANK.items():
        if key in degree_str:
            return rank
    return 0


def _skill_match(resume_skills: List[str], jd: JobRequirements) -> Tuple[float, List[str], List[str]]:
    """Return (score 0-100, matched, missing) for required skills.

    preferred_skills act as a small bonus capped at +10.
    """
    resume_set: Set[str] = {normalize_skill(s) for s in resume_skills if s}
    required = [s for s in jd.required_skills if s]
    preferred = [s for s in jd.preferred_skills if s]

    if not required:
        # JD has no hard requirements; full credit, no penalty
        matched_preferred = [p for p in preferred if normalize_skill(p) in resume_set]
        return (100.0, matched_preferred, [])

    matched = [s for s in required if normalize_skill(s) in resume_set]
    missing = [s for s in required if normalize_skill(s) not in resume_set]
    base = (len(matched) / len(required)) * 100

    bonus = 0.0
    if preferred:
        pref_matched = [p for p in preferred if normalize_skill(p) in resume_set]
        bonus = min(10.0, (len(pref_matched) / len(preferred)) * 10)

    return (min(100.0, base + bonus), matched, missing)


def _experience_match(resume_years: float | None, jd_years: float | None) -> float:
    if jd_years is None:
        return 100.0  # JD doesn't care, candidate gets full credit
    if resume_years is None:
        return 0.0
    if resume_years >= jd_years:
        # Reward meeting the bar fully; cap excess at +0 since over-qualification
        # isn't always a positive signal (cost, retention etc).
        return 100.0
    # Partial credit proportional to gap
    return max(0.0, (resume_years / jd_years) * 100)


def _education_match(resume: ResumeData, jd: JobRequirements) -> float:
    if not jd.min_education:
        return 100.0
    jd_rank = _education_level(jd.min_education)
    if not resume.background.education:
        return 0.0
    highest = max(
        (_education_level(e.degree) for e in resume.background.education),
        default=0,
    )
    if highest >= jd_rank:
        return 100.0
    if jd_rank == 0:
        return 100.0
    return max(0.0, (highest / jd_rank) * 100)


def _keyword_overlap(resume: ResumeData, jd: JobRequirements) -> float:
    if not jd.keywords:
        return 100.0
    # Build a haystack from skills + summary + project descriptions
    bits: List[str] = list(resume.skills)
    if resume.summary:
        bits.append(resume.summary)
    for p in resume.background.projects:
        if p.description:
            bits.append(p.description)
        bits.extend(p.tech_stack)
    haystack = " ".join(bits).lower()

    hits = sum(1 for kw in jd.keywords if kw.lower() in haystack)
    return (hits / len(jd.keywords)) * 100


def _grade(score: float) -> str:
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 55:
        return "C"
    return "D"


def _qualitative_prompt(resume: ResumeData, jd: JobRequirements) -> Tuple[str, str]:
    system = (
        "你是资深 HR 与技术面试官。基于候选人简历和岗位 JD 给出整体匹配度评分。"
        '只返回如下 JSON：{"score": <0-100 整数>, "reason": "<不超过 80 字的中文解释>"}'
        "。不要任何其他文字。"
    )
    user = (
        f"候选人画像：{resume.model_dump_json(exclude_none=True)}\n\n"
        f"岗位要求：{jd.model_dump_json(exclude_none=True)}"
    )
    return system, user


def match(
    resume: ResumeData,
    jd: JobRequirements,
    *,
    use_llm: bool = True,
) -> MatchResponse:
    """Compute a match between a parsed resume and a parsed JD.

    `use_llm=False` disables the qualitative dimension — useful when the
    DashScope key is missing or to keep tests deterministic.
    """
    skill_score, matched, missing = _skill_match(resume.skills, jd)
    exp_score = _experience_match(resume.background.years_of_experience, jd.min_years_experience)
    edu_score = _education_match(resume, jd)
    kw_score = _keyword_overlap(resume, jd)

    rule_score = (
        skill_score * WEIGHTS["skill"]
        + exp_score * WEIGHTS["experience"]
        + edu_score * WEIGHTS["education"]
        + kw_score * WEIGHTS["keyword"]
    )

    llm_score: float | None = None
    llm_reason: str = ""
    if use_llm:
        try:
            system, user = _qualitative_prompt(resume, jd)
            data = get_llm().score_qualitatively(system_prompt=system, user_prompt=user)
            raw = data.get("score")
            if isinstance(raw, (int, float)):
                llm_score = max(0.0, min(100.0, float(raw)))
            llm_reason = str(data.get("reason", ""))[:200]
        except Exception as exc:  # noqa: BLE001 — degrade gracefully
            logger.warning("LLM qualitative scoring failed, degrading: %s", exc)

    if llm_score is not None:
        final = rule_score * (1 - LLM_BLEND) + llm_score * LLM_BLEND
    else:
        final = rule_score

    final = round(final, 1)

    explanation = _build_explanation(
        final=final,
        breakdown=ScoreBreakdown(
            skill_match=round(skill_score, 1),
            experience_match=round(exp_score, 1),
            education_match=round(edu_score, 1),
            keyword_overlap=round(kw_score, 1),
            llm_qualitative=None if llm_score is None else round(llm_score, 1),
        ),
        matched=matched,
        missing=missing,
        llm_reason=llm_reason,
    )

    return MatchResponse(
        total_score=final,
        grade=_grade(final),
        breakdown=ScoreBreakdown(
            skill_match=round(skill_score, 1),
            experience_match=round(exp_score, 1),
            education_match=round(edu_score, 1),
            keyword_overlap=round(kw_score, 1),
            llm_qualitative=None if llm_score is None else round(llm_score, 1),
        ),
        matched_skills=matched,
        missing_skills=missing,
        job_requirements=jd,
        explanation=explanation,
    )


def _build_explanation(
    *,
    final: float,
    breakdown: ScoreBreakdown,
    matched: List[str],
    missing: List[str],
    llm_reason: str,
) -> str:
    parts = [f"综合匹配度 {final:.1f}/100。"]
    parts.append(
        f"技能 {breakdown.skill_match:.0f}、经验 {breakdown.experience_match:.0f}、"
        f"学历 {breakdown.education_match:.0f}、关键词 {breakdown.keyword_overlap:.0f}。"
    )
    if matched:
        parts.append(f"命中技能：{', '.join(matched[:6])}。")
    if missing:
        parts.append(f"缺失技能：{', '.join(missing[:6])}。")
    if llm_reason:
        parts.append(f"AI 评估：{llm_reason}")
    return " ".join(parts)
