from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.entities import Application, ApplicationStatusEvent, Candidate, Job
from ..schemas.contracts import ApplicationInput, ApplicationPatchInput
from ..utils.helpers import visible_record, visible_records


def create_application(db: Session, payload: ApplicationInput) -> Application:
    if not visible_record(db, Candidate, payload.candidate_id) or not visible_record(db, Job, payload.job_id):
        raise HTTPException(404, "Candidate or job not found")
    existing = visible_records(db, Application).filter_by(candidate_id=payload.candidate_id, job_id=payload.job_id).first()
    if existing:
        raise HTTPException(409, "This candidate has already applied to this job")
    application = Application(**payload.model_dump())
    db.add(application)
    db.flush()
    db.add(ApplicationStatusEvent(application_id=application.id, status=application.status, note="Application created"))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "This candidate has already applied to this job.") from exc
    db.refresh(application)
    return application


def update_application(db: Session, application_id: int, payload: ApplicationPatchInput) -> Application:
    application = visible_record(db, Application, application_id)
    if not application:
        raise HTTPException(404, "Application not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("status") and changes["status"] != application.status:
        application.status = changes["status"]
        application.status_history.append(
            ApplicationStatusEvent(status=changes["status"], note=changes.get("notes", ""))
        )
    if "notes" in changes:
        application.notes = changes["notes"] or ""
    db.commit()
    return application


def delete_application(db: Session, application_id: int) -> None:
    application = visible_record(db, Application, application_id)
    if not application:
        raise HTTPException(404, "Application not found")
    db.delete(application)
    db.commit()
