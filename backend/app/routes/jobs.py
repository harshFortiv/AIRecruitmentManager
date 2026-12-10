from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Job
from ..schemas.contracts import JobInput, JobPatchInput
from ..services.job_service import create_job as create_job_record, delete_job as delete_job_record, update_job as update_job_record
from ..utils.helpers import application_json, job_json, visible_record, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
@router.get("/jobs")
def list_jobs(search: str = "", db: Session = Depends(get_db)):
    query = visible_records(db, Job)
    if search.strip():
        query = query.filter(or_(Job.title.ilike(f"%{search}%"), Job.department.ilike(f"%{search}%")))
    return [job_json(j) for j in query.order_by(Job.created_at.desc()).all()]


@router.post("/jobs")
def create_job(payload: JobInput, db: Session = Depends(get_db)):
    return job_json(create_job_record(db, payload))


@router.patch("/jobs/{job_id}")
def update_job(job_id: int, payload: JobPatchInput, db: Session = Depends(get_db)):
    return job_json(update_job_record(db, job_id, payload))


@router.delete("/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    delete_job_record(db, job_id)
    return {"deleted": True}


@router.get("/jobs/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = visible_record(db, Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    data = job_json(job)
    data["applicants"] = [application_json(a) for a in job.applications if DEMO_MODE or not a.is_demo]
    return data
