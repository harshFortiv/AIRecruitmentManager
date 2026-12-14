import json
import os
import re
import secrets
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..ai.cv_parser import extract_resume, extract_resume_profile
from ..ai.gemini_client import screen_resume_text
from ..core.authorization import require_recruiter
from ..core.config import DEMO_MODE, UPLOAD_DIR
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Application, ApplicationStatusEvent, Candidate, Job, ScreeningResult
from ..schemas.contracts import ScreeningMatchOutput, ScreeningRequest
from ..services.screening_service import (
    list_job_matches,
    match_job_candidates,
    screen_application as screen_application_record,
    screening_match_json,
)
from ..utils.helpers import application_json, parse_text, serialize, visible_record, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)], tags=["Resume Screening"])


@router.post("/applications/{application_id}/screen", dependencies=[Depends(require_recruiter)])
def screen_application(application_id: int, payload: ScreeningRequest, db: Session = Depends(get_db)):
    record = screen_application_record(db, application_id, payload)
    result = serialize(record, [
        "id", "application_id", "score", "matched_skills", "missing_skills",
        "explanation", "experience_summary", "resume_summary", "education_summary",
        "score_breakdown", "recommendation", "created_at",
    ])
    result["score_breakdown"] = json.loads(record.score_breakdown or "{}")
    return result


@router.post(
    "/jobs/{job_id}/match-candidates",
    dependencies=[Depends(require_recruiter)],
    response_model=list[ScreeningMatchOutput],
    summary="Match applicants against a job",
    description=(
        "Scores existing applicants using stored resume/profile evidence. "
        "Identical inputs reuse the previous saved result."
    ),
)
def match_candidates_for_job(job_id: int, db: Session = Depends(get_db)):
    return [
        screening_match_json(application, result)
        for application, result in match_job_candidates(db, job_id)
    ]


@router.post(
    "/jobs/{job_id}/candidates/{candidate_id}/match",
    dependencies=[Depends(require_recruiter)],
    response_model=ScreeningMatchOutput,
    summary="Match one applicant against a job",
)
def match_candidate_for_job(job_id: int, candidate_id: int, db: Session = Depends(get_db)):
    result = match_job_candidates(db, job_id, candidate_id)
    application, screening = result[0]
    return screening_match_json(application, screening)


@router.get(
    "/jobs/{job_id}/matches",
    response_model=list[ScreeningMatchOutput],
    summary="List saved job screening results",
)
def get_job_matches(job_id: int, db: Session = Depends(get_db)):
    return [
        screening_match_json(application, result)
        for application, result in list_job_matches(db, job_id)
    ]


@router.post("/jobs/{job_id}/screen-resumes", dependencies=[Depends(require_recruiter)])
async def screen_uploaded_resumes(
    job_id: int,
    files: list[UploadFile] = File(...),
    consent_to_gemini: bool = Form(...),
    db: Session = Depends(get_db),
):
    job = visible_record(db, Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if not consent_to_gemini:
        raise HTTPException(400, "Confirm consent to send these resumes to Gemini before screening.")
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(503, "AI screening is unavailable. Configure GEMINI_API_KEY and try again.")
    if not files or len(files) > 10:
        raise HTTPException(400, "Upload between 1 and 10 resumes.")
    saved_paths: list[Path] = []
    created_applications: list[Application] = []
    seen_emails: set[str] = set()
    try:
        for file in files:
            raw = await file.read(10 * 1024 * 1024 + 1)
            resume_text = extract_resume(file.filename or "", raw)
            profile = extract_resume_profile(resume_text)
            filename = Path(file.filename or "resume.pdf").name
            email = profile["email"]
            if email and visible_records(db, Candidate).filter(func.lower(Candidate.email) == email.lower()).first():
                raise HTTPException(409, f"A candidate with {email} already exists. Upload this resume to that profile.")
            if email and email.lower() in seen_emails:
                raise HTTPException(409, f"Duplicate resume for {email} in this batch.")
            if email:
                seen_emails.add(email.lower())
            screening = screen_resume_text(resume_text, job)
            candidate_name = profile["name"] or Path(filename).stem.replace("_", " ").replace("-", " ").strip()
            candidate = Candidate(
                name=candidate_name[:160] or "Candidate",
                email=email,
                phone=profile["phone"],
                skills=json.dumps(profile["skills"]),
                experience=profile["experience"],
                education=profile["education"],
                experience_summary=profile["experience_summary"],
                resume_text=resume_text,
            )
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
            path = UPLOAD_DIR / f"screen_{secrets.token_hex(6)}_{safe_name}"
            path.write_bytes(raw)
            saved_paths.append(path)
            candidate.resume_path = str(path)
            db.add(candidate)
            db.flush()
            application = Application(candidate_id=candidate.id, job_id=job.id, status="Screening")
            db.add(application)
            db.flush()
            db.add(ApplicationStatusEvent(application_id=application.id, status=application.status, note="Created by resume screening"))
            db.add(ScreeningResult(
                application_id=application.id,
                score=screening.score,
                matched_skills=json.dumps(screening.matched_skills),
                missing_skills=json.dumps(screening.missing_skills),
                explanation=screening.explanation,
                experience_summary=screening.experience_summary,
                resume_summary=" ".join(resume_text.split())[:500],
                education_summary=profile["education"],
                recommendation=screening.recommendation,
            ))
            created_applications.append(application)
        db.commit()
    except Exception:
        db.rollback()
        for path in saved_paths:
            if path.is_file():
                path.unlink()
        raise
    return [application_json(application) for application in created_applications]


@router.get("/screenings")
def list_screenings(db: Session = Depends(get_db)):
    query = db.query(ScreeningResult).join(Application).join(Candidate)
    if not DEMO_MODE:
        query = query.filter(
            Application.is_demo.is_(False),
            Candidate.is_demo.is_(False),
        )
    rows = query.order_by(ScreeningResult.created_at.desc()).all()
    return [screening_match_json(row.application, row) for row in rows]
