from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.authorization import require_recruiter
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Application
from ..schemas.contracts import ApplicationInput, ApplicationPatchInput
from ..services.application_service import (
    create_application as create_application_record,
    delete_application as delete_application_record,
    update_application as update_application_record,
)
from ..utils.helpers import application_json, interview_json, serialize, visible_record, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
@router.get("/applications")
def list_applications(db: Session = Depends(get_db)):
    return [application_json(a) for a in visible_records(db, Application).order_by(Application.applied_at.desc()).all()]


@router.post("/applications", dependencies=[Depends(require_recruiter)])
def create_application(payload: ApplicationInput, db: Session = Depends(get_db)):
    application = create_application_record(db, payload)
    return application_json(application)


@router.get("/applications/{application_id}")
def get_application(application_id: int, db: Session = Depends(get_db)):
    application = visible_record(db, Application, application_id)
    if not application:
        raise HTTPException(404, "Application not found")
    result = application_json(application)
    result["screenings"] = [
        serialize(screening, ["id", "score", "matched_skills", "missing_skills", "explanation", "experience_summary", "recommendation", "created_at"])
        for screening in application.screenings
    ]
    result["interviews"] = [interview_json(interview) for interview in application.interviews]
    return result


@router.patch("/applications/{application_id}", dependencies=[Depends(require_recruiter)])
def update_application(application_id: int, payload: ApplicationPatchInput, db: Session = Depends(get_db)):
    application = update_application_record(db, application_id, payload)
    return application_json(application)


@router.delete("/applications/{application_id}", dependencies=[Depends(require_recruiter)])
def delete_application(application_id: int, db: Session = Depends(get_db)):
    delete_application_record(db, application_id)
    return {"deleted": True}
