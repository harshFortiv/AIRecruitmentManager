from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..core.config import DEMO_MODE
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Application, Candidate, Interview, Job
from ..utils.datetime import utcnow
from ..utils.helpers import application_json, interview_json, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    active_jobs = visible_records(db, Job).filter(Job.status == "Open").count()
    shortlisted = db.query(Application.candidate_id).filter(
        *([] if DEMO_MODE else [Application.is_demo.is_(False)]),
        Application.status.in_(["Shortlisted", "Interview", "Offer"]),
    ).distinct().count()
    pipeline_statuses = ["New", "Review", "Screening", "Shortlisted", "Interview", "Offer", "Hired", "Rejected"]
    return {
        "total_candidates": visible_records(db, Candidate).count(),
        "active_jobs": active_jobs,
        "applications": visible_records(db, Application).count(),
        "shortlisted": shortlisted,
        "upcoming_interviews": visible_records(db, Interview).filter(Interview.scheduled_at >= utcnow(), Interview.status == "Scheduled").count(),
        "pipeline": [{"name": status, "value": visible_records(db, Application).filter(Application.status == status).count()} for status in pipeline_statuses],
        "recent_applications": [application_json(a) for a in visible_records(db, Application).order_by(Application.applied_at.desc()).limit(5).all()],
        "upcoming": [interview_json(i) for i in visible_records(db, Interview).filter(Interview.scheduled_at >= utcnow(), Interview.status == "Scheduled").order_by(Interview.scheduled_at).limit(4).all()],
    }
