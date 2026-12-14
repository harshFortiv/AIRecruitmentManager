from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..core.authorization import require_recruiter
from ..core.config import DEMO_MODE
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Job
from ..schemas.contracts import JobInput, JobPatchInput
from ..services.job_service import create_job as create_job_record, delete_job as delete_job_record, update_job as update_job_record
from ..utils.helpers import application_json, job_json, visible_record, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)], tags=["Jobs"])


@router.get("/jobs", summary="List and search job openings")
def list_jobs(search: str = "", db: Session = Depends(get_db)):
    query = visible_records(db, Job)
    search_term = search.strip()
    if search_term:
        like = f"%{search_term}%"
        query = query.filter(
            or_(
                Job.title.ilike(like),
                Job.department.ilike(like),
                Job.location.ilike(like),
            )
        )
    return [job_json(j) for j in query.order_by(Job.created_at.desc()).all()]


@router.post("/jobs", summary="Create a job opening", dependencies=[Depends(require_recruiter)])
def create_job(payload: JobInput, db: Session = Depends(get_db)):
    return job_json(create_job_record(db, payload))


@router.patch(
    "/jobs/{job_id}",
    summary="Update or deactivate a job opening",
    description="Set status to 'Closed' to deactivate the opening. Set it to 'Open' to reactivate it.",
    dependencies=[Depends(require_recruiter)],
)
def update_job(job_id: int, payload: JobPatchInput, db: Session = Depends(get_db)):
    return job_json(update_job_record(db, job_id, payload))


@router.delete("/jobs/{job_id}", summary="Delete a job opening", dependencies=[Depends(require_recruiter)])
def delete_job(job_id: int, db: Session = Depends(get_db)):
    delete_job_record(db, job_id)
    return {"deleted": True}


@router.get("/jobs/{job_id}", summary="Get job opening and applicants")
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = visible_record(db, Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    data = job_json(job)
    data["applicants"] = [application_json(a) for a in job.applications if DEMO_MODE or not a.is_demo]
    return data
