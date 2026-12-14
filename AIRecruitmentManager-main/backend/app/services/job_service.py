import json

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models.entities import Job
from ..schemas.contracts import JobInput, JobPatchInput
from ..utils.helpers import visible_record


def create_job(db: Session, payload: JobInput) -> Job:
    job = Job(**{**payload.model_dump(exclude={"skills"}), "skills": json.dumps(payload.skills)})
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def update_job(db: Session, job_id: int, payload: JobPatchInput) -> Job:
    job = visible_record(db, Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(job, key, json.dumps(value) if key == "skills" else value)
    db.commit()
    db.refresh(job)
    return job


def delete_job(db: Session, job_id: int) -> None:
    job = visible_record(db, Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    db.delete(job)
    db.commit()
