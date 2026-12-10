import json

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..ai.gemini_client import screen_resume_text
from ..models.entities import Application, ScreeningResult
from ..schemas.contracts import ScreeningRequest
from ..utils.helpers import visible_record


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
        recommendation=result.recommendation,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
