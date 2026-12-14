import json

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..ai.cv_parser import extract_resume_profile
from ..ai.gemini_client import screen_resume_text
from ..ai.matching import assess_candidate
from ..core.config import DEMO_MODE
from ..models.entities import Application, Candidate, Job, ScreeningResult
from ..schemas.contracts import ScreeningRequest
from ..utils.helpers import parse_text, visible_record, visible_records


def _applications_for_job(
    db: Session,
    job_id: int,
    candidate_id: int | None = None,
) -> tuple[Job, list[Application]]:
    job = visible_record(db, Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found.")

    if candidate_id is not None and not visible_record(db, Candidate, candidate_id):
        raise HTTPException(404, "Candidate not found.")

    query = visible_records(db, Application).filter(Application.job_id == job_id)
    if not DEMO_MODE:
        query = query.join(Candidate).filter(Candidate.is_demo.is_(False))
    if candidate_id is not None:
        query = query.filter(Application.candidate_id == candidate_id)

    applications = query.order_by(Application.applied_at.desc()).all()
    if candidate_id is not None and not applications:
        raise HTTPException(404, "Candidate has no application for this job.")
    return job, applications


def _latest_result(db: Session, application_id: int) -> ScreeningResult | None:
    return (
        db.query(ScreeningResult)
        .filter(ScreeningResult.application_id == application_id)
        .order_by(ScreeningResult.created_at.desc(), ScreeningResult.id.desc())
        .first()
    )


def _resume_excerpt(candidate: Candidate) -> str:
    if candidate.resume_text and candidate.resume_text.strip():
        excerpt = " ".join(candidate.resume_text.split())
        return excerpt[:500] + ("…" if len(excerpt) > 500 else "")
    facts = []
    if candidate.title:
        facts.append(f"Recorded title: {candidate.title}.")
    skills = parse_text(candidate.skills)
    if skills:
        facts.append(f"Recorded skills: {', '.join(skills)}.")
    return " ".join(facts)


def screening_match_json(application: Application, result: ScreeningResult) -> dict:
    candidate = application.candidate
    try:
        breakdown = json.loads(result.score_breakdown or "{}")
    except json.JSONDecodeError:
        breakdown = {}

    education = result.education_summary or candidate.education or ""
    if not education and candidate.resume_text:
        education = extract_resume_profile(candidate.resume_text)["education"]

    return {
        "id": result.id,
        "application_id": application.id,
        "candidate_id": candidate.id,
        "job_id": application.job_id,
        "candidate": candidate.name,
        "candidate_title": candidate.title or "",
        "job": application.job.title,
        "application_status": application.status,
        "score": result.score,
        "matched_skills": parse_text(result.matched_skills),
        "missing_skills": parse_text(result.missing_skills),
        "experience_summary": result.experience_summary or "",
        "education_summary": education,
        "resume_summary": result.resume_summary or _resume_excerpt(candidate),
        "explanation": result.explanation or "",
        "score_breakdown": breakdown,
        "recommendation": result.recommendation or "Review",
        "created_at": result.created_at,
    }


def match_job_candidates(
    db: Session,
    job_id: int,
    candidate_id: int | None = None,
) -> list[tuple[Application, ScreeningResult]]:
    job, applications = _applications_for_job(db, job_id, candidate_id)
    matched_results = []
    for application in applications:
        assessment = assess_candidate(application.candidate, job)
        cached = (
            db.query(ScreeningResult)
            .filter(
                ScreeningResult.application_id == application.id,
                ScreeningResult.input_fingerprint == assessment.input_fingerprint,
            )
            .order_by(ScreeningResult.created_at.desc(), ScreeningResult.id.desc())
            .first()
        )
        if cached:
            matched_results.append((application, cached))
            continue

        record = ScreeningResult(
            application_id=application.id,
            score=assessment.score,
            matched_skills=json.dumps(assessment.matched_skills),
            missing_skills=json.dumps(assessment.missing_skills),
            explanation=assessment.explanation,
            experience_summary=assessment.experience_summary,
            resume_summary=assessment.resume_summary,
            education_summary=assessment.education_summary,
            score_breakdown=json.dumps(assessment.score_breakdown),
            input_fingerprint=assessment.input_fingerprint,
            recommendation=assessment.recommendation,
        )
        db.add(record)
        db.flush()
        matched_results.append((application, record))

    if matched_results:
        db.commit()
        for application, record in matched_results:
            db.refresh(record)
    return matched_results


def list_job_matches(
    db: Session,
    job_id: int,
) -> list[tuple[Application, ScreeningResult]]:
    _job, applications = _applications_for_job(db, job_id)
    results = []
    for application in applications:
        latest = _latest_result(db, application.id)
        if latest:
            results.append((application, latest))
    return results


def screen_application(db: Session, application_id: int, request: ScreeningRequest) -> ScreeningResult:
    application = visible_record(db, Application, application_id)
    if not application:
        raise HTTPException(404, "Application not found")
    if not request.consent_to_gemini:
        raise HTTPException(400, "Confirm consent to send this resume to Gemini before screening.")
    if not application.candidate.resume_text:
        raise HTTPException(422, "Upload and parse a candidate resume before screening.")
    result = screen_resume_text(application.candidate.resume_text, application.job)
    record = ScreeningResult(
        application_id=application.id,
        score=result.score,
        matched_skills=json.dumps(result.matched_skills),
        missing_skills=json.dumps(result.missing_skills),
        explanation=result.explanation,
        experience_summary=result.experience_summary,
        resume_summary=_resume_excerpt(application.candidate),
        education_summary=application.candidate.education or "",
        recommendation=result.recommendation,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
