from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..core.authorization import require_recruiter
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Interview
from ..schemas.contracts import FeedbackInput, InterviewInput, InterviewPatchInput
from ..services.interview_service import (
    create_feedback as create_interview_feedback,
    create_interview as create_interview_record,
    update_interview as update_interview_record,
)
from ..utils.helpers import interview_json, serialize, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
@router.get("/interviews")
def list_interviews(db: Session = Depends(get_db)):
    return [interview_json(i) for i in visible_records(db, Interview).order_by(Interview.scheduled_at).all()]


@router.post("/interviews", dependencies=[Depends(require_recruiter)])
def create_interview(payload: InterviewInput, db: Session = Depends(get_db)):
    interview = create_interview_record(db, payload)
    return interview_json(interview)


@router.patch("/interviews/{interview_id}", dependencies=[Depends(require_recruiter)])
def update_interview(interview_id: int, payload: InterviewPatchInput, db: Session = Depends(get_db)):
    interview = update_interview_record(db, interview_id, payload)
    return interview_json(interview)


@router.post("/interviews/{interview_id}/feedback", dependencies=[Depends(require_recruiter)])
def create_feedback(interview_id: int, payload: FeedbackInput, db: Session = Depends(get_db)):
    feedback = create_interview_feedback(db, interview_id, payload)
    return serialize(feedback, ["id", "interview_id", "rating", "comments", "recommendation", "created_at"])
