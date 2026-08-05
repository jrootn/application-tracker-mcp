"""Deterministic fit analysis.

This module deliberately does not invent experience. An MCP client/LLM can use
the returned evidence to draft documents, while the user remains responsible for
the final factual claims.
"""

from __future__ import annotations

import re
from typing import Any


def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def analyse_fit(profile: dict[str, Any], job_description: str) -> dict[str, Any]:
    """Match declared profile skills against a job description without hallucinating."""

    job = _normalise(job_description)
    skills = [str(skill).strip() for skill in profile.get("skills", []) if str(skill).strip()]
    evidence = [str(item).strip() for item in profile.get("evidence", []) if str(item).strip()]
    matched_skills = [skill for skill in skills if _normalise(skill) in job]
    missing_skills = [skill for skill in skills if skill not in matched_skills]
    matched_evidence = [item for item in evidence if any(word in job for word in _keywords(item))]
    score = round(100 * len(matched_skills) / len(skills)) if skills else 0
    return {
        "score_is_keyword_coverage_only": score,
        "matched_skills": matched_skills,
        "profile_skills_not_named_in_job": missing_skills,
        "possibly_relevant_evidence": matched_evidence,
        "warning": "This is a drafting aid, not an eligibility or hiring prediction. Do not add claims absent from the profile.",
    }


def _keywords(value: str) -> list[str]:
    return [word for word in re.findall(r"[a-zA-Z][a-zA-Z0-9+.#-]{2,}", value.casefold()) if len(word) > 3]
