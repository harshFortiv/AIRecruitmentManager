from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Mapping

from ..core.config import SCREENING_WEIGHTS
from ..models.entities import Candidate, Job
from ..utils.helpers import parse_text
from .cv_parser import extract_resume_profile

_EXPERIENCE_PATTERN = re.compile(
    r"(?<!\d)(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?experience",
    re.IGNORECASE,
)
_EDUCATION_MARKERS = re.compile(
    r"\b(?:degree|bachelor|b\.?a\.?|b\.?s\.?|master|m\.?a\.?|m\.?s\.?|mba|"
    r"ph\.?d|doctorate|diploma|education|university|college|certification|certified)\b",
    re.IGNORECASE,
)
_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "this", "to", "with",
    "will", "you", "your", "years", "year", "experience", "required",
    "requirements", "requirement", "qualifications", "qualification",
}
_PROTECTED_TERMS = {
    "age", "aged", "young", "old", "birth", "gender", "sex", "male",
    "female", "man", "woman", "men", "women", "race", "racial",
    "ethnicity", "ethnic", "religion", "religious", "christian", "muslim",
    "jewish", "hindu", "buddhist", "marital", "married", "single",
    "divorced", "pregnancy", "pregnant", "disability", "disabled",
    "veteran", "nationality", "national", "citizenship", "citizen",
    "orientation", "sexual", "transgender", "pronoun", "pronouns", "native",
}
_STOP_WORDS |= _PROTECTED_TERMS
_EDUCATION_STOP_WORDS = _STOP_WORDS | {
    "academic", "bachelor", "bachelors", "college", "certification",
    "certified", "degree", "diploma", "doctorate", "education", "master",
    "masters", "mba", "phd", "university",
}


@dataclass(frozen=True)
class MatchAssessment:
    score: int
    matched_skills: list[str]
    missing_skills: list[str]
    explanation: str
    experience_summary: str
    education_summary: str
    resume_summary: str
    recommendation: str
    score_breakdown: dict[str, Any]
    input_fingerprint: str


def _tokens(text: str, excluded: set[str] = _STOP_WORDS) -> set[str]:
    return {
        token.casefold()
        for token in re.findall(r"[A-Za-z0-9+#]+(?:\.[A-Za-z0-9+#]+)*", text)
        if len(token) > 1 and not token.isdigit() and token.casefold() not in excluded
    }


def _contains_skill(text: str, skill: str) -> bool:
    escaped = re.escape(skill.strip())
    if not escaped:
        return False
    return re.search(rf"(?<![\w+#.]){escaped}(?![\w+#.])", text, re.IGNORECASE) is not None


def _profile_facts(candidate: Candidate) -> tuple[str, list[str], str, float | None]:
    resume_text = candidate.resume_text or ""
    parsed = extract_resume_profile(resume_text) if resume_text.strip() else {}
    education = candidate.education.strip() or parsed.get("education", "")
    experience_summary = candidate.experience_summary.strip() or parsed.get("experience_summary", "")
    skills = list(dict.fromkeys(parse_text(candidate.skills) + parsed.get("skills", [])))

    experience = float(candidate.experience) if candidate.experience and candidate.experience > 0 else None
    if experience is None:
        experience_text = "\n".join((resume_text, experience_summary))
        match = _EXPERIENCE_PATTERN.search(experience_text)
        if match:
            experience = float(match.group(1))

    return education, skills, experience_summary, experience


def _resume_summary(candidate: Candidate, skills: list[str], experience: float | None) -> str:
    if candidate.resume_text and candidate.resume_text.strip():
        excerpt = " ".join(candidate.resume_text.split())
        return excerpt[:500] + ("…" if len(excerpt) > 500 else "")

    facts = []
    if candidate.title.strip():
        facts.append(f"Recorded title: {candidate.title.strip()}.")
    if experience is not None:
        facts.append(f"Recorded experience: {experience:g} years.")
    if skills:
        facts.append(f"Recorded skills: {', '.join(skills)}.")
    return " ".join(facts) if facts else "No resume text or profile details are available."


def assess_candidate(
    candidate: Candidate,
    job: Job,
    weights: Mapping[str, float] = SCREENING_WEIGHTS,
) -> MatchAssessment:
    """Score only resume/profile evidence; unavailable components are not penalized."""
    resume_text = candidate.resume_text or ""
    education, candidate_skills, experience_summary, experience = _profile_facts(candidate)
    required_skills = list(dict.fromkeys(parse_text(job.skills)))
    evidence_text = "\n".join(
        (
            resume_text,
            candidate.title or "",
            candidate.experience_summary or "",
            candidate.education or "",
            " ".join(parse_text(candidate.skills)),
        )
    )
    has_skill_evidence = bool(resume_text.strip() or parse_text(candidate.skills))

    matched_skills = [
        skill
        for skill in required_skills
        if skill.casefold() in {item.casefold() for item in candidate_skills}
        or _contains_skill(evidence_text, skill)
    ]
    matched_lookup = {skill.casefold() for skill in matched_skills}
    missing_skills = [skill for skill in required_skills if skill.casefold() not in matched_lookup]

    component_scores: dict[str, float | None] = {
        "skills": (
            100 * len(matched_skills) / len(required_skills)
            if required_skills and has_skill_evidence
            else None
        ),
        "experience": None,
        "education": None,
        "description": None,
    }
    component_notes: dict[str, str] = {}

    if required_skills:
        if has_skill_evidence:
            component_notes["skills"] = (
                f"{len(matched_skills)} of {len(required_skills)} required skills "
                "were evidenced in the stored resume/profile."
            )
        else:
            component_notes["skills"] = "No resume or skill profile was available to assess required skills."
    else:
        component_notes["skills"] = "The job has no listed required skills; this factor was not scored."

    if job.experience_min > 0 and experience is not None:
        component_scores["experience"] = min(experience / job.experience_min, 1.0) * 100
        component_notes["experience"] = (
            f"Stored resume/profile information records {experience:g} years against "
            f"a {job.experience_min:g}-year minimum."
        )
    elif job.experience_min > 0:
        component_notes["experience"] = "Experience is not recorded; this factor was not scored."
    else:
        component_notes["experience"] = "The job has no minimum experience requirement; this factor was not scored."

    education_requirements = "\n".join((job.qualifications or "", job.description or ""))
    education_is_relevant = _EDUCATION_MARKERS.search(education_requirements) is not None
    required_education_terms = _tokens(education_requirements, _EDUCATION_STOP_WORDS)
    candidate_education_terms = _tokens(education, _EDUCATION_STOP_WORDS)
    if education_is_relevant and required_education_terms and candidate_education_terms:
        component_scores["education"] = (
            100 * len(required_education_terms & candidate_education_terms)
            / len(required_education_terms)
        )
        component_notes["education"] = "Score reflects explicit term overlap with the recorded education."
    elif education_is_relevant and not education:
        component_notes["education"] = "Education information is not recorded; this factor was not scored."
    else:
        component_notes["education"] = "No specific education requirement could be compared; this factor was not scored."

    job_description_terms = _tokens("\n".join((job.title or "", job.description or "")))
    candidate_terms = _tokens(
        "\n".join(
            (
                resume_text,
                candidate.title or "",
                candidate.experience_summary or "",
                candidate.education or "",
                " ".join(candidate_skills),
            )
        )
    )
    if job_description_terms and candidate_terms:
        component_scores["description"] = (
            100 * len(job_description_terms & candidate_terms) / len(job_description_terms)
        )
        component_notes["description"] = (
            "Score reflects shared meaningful terms in the job description and stored profile/resume."
        )
    else:
        component_notes["description"] = "Job description or candidate evidence is insufficient; this factor was not scored."

    available = [
        name
        for name, score in component_scores.items()
        if score is not None and weights.get(name, 0) > 0
    ]
    configured_total = sum(weights[name] for name in available)
    if configured_total:
        effective_weights = {name: weights[name] / configured_total for name in available}
        contributions = {
            name: round((component_scores[name] or 0) * effective_weights[name], 2)
            for name in available
        }
        score = int(round(sum(contributions.values())))
    else:
        effective_weights = {}
        contributions = {}
        score = 0

    score_breakdown = {
        "method": "Weighted average of available evidence components; unavailable factors are excluded and remaining weights normalized.",
        "configured_weights": dict(weights),
        "component_scores": {
            name: round(value, 2) if value is not None else None
            for name, value in component_scores.items()
        },
        "effective_weights": effective_weights,
        "contributions": contributions,
        "notes": component_notes,
    }

    if not available:
        recommendation = "Insufficient information"
        explanation = (
            "Insufficient stored resume/profile evidence to calculate a meaningful match. "
            "A score of 0 here means no factors could be assessed, not that the candidate is unqualified."
        )
    else:
        recommendation = (
            "Strong evidence match" if score >= 75
            else "Potential evidence match" if score >= 50
            else "Limited evidence match"
        )
        explanation = (
            f"Evidence-based match score: {score}/100. "
            + " ".join(component_notes.values())
            + " This score supports recruiter review and is not a hiring decision."
        )

    if experience_summary:
        relevant_experience = " ".join(experience_summary.split())[:1200]
    elif experience is not None:
        relevant_experience = f"Stored resume/profile information records {experience:g} years of experience."
    else:
        relevant_experience = "No relevant experience details are recorded."

    resume_summary = _resume_summary(candidate, candidate_skills, experience)
    education_summary = " ".join(education.split())[:1200] if education else ""

    fingerprint_payload = {
        "candidate": {
            "resume_text": resume_text,
            "skills": parse_text(candidate.skills),
            "title": candidate.title,
            "experience": candidate.experience,
            "experience_summary": candidate.experience_summary,
            "education": candidate.education,
        },
        "job": {
            "title": job.title,
            "description": job.description,
            "skills": required_skills,
            "qualifications": job.qualifications,
            "experience_min": job.experience_min,
        },
        "weights": dict(weights),
    }
    fingerprint = hashlib.sha256(
        json.dumps(fingerprint_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    return MatchAssessment(
        score=score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        explanation=explanation,
        experience_summary=relevant_experience,
        education_summary=education_summary,
        resume_summary=resume_summary,
        recommendation=recommendation,
        score_breakdown=score_breakdown,
        input_fingerprint=fingerprint,
    )
