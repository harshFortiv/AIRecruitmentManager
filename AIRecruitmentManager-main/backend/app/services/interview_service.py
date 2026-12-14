from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models.entities import Application, Interview, InterviewFeedback
from ..schemas.contracts import FeedbackInput, InterviewInput, InterviewPatchInput
from ..utils.helpers import visible_record


def create_interview(db: Session, payload: InterviewInput) -> Interview:
    if not visible_record(db, Application, payload.application_id):
        raise HTTPException(404, "Application not found")
    interview = Interview(**payload.model_dump())
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return interview


def update_interview(db: Session, interview_id: int, payload: InterviewPatchInput) -> Interview:
    interview = visible_record(db, Interview, interview_id)
    if not interview:
        raise HTTPException(404, "Interview not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(interview, key, value)
    db.commit()
    return interview


def create_feedback(db: Session, interview_id: int, payload: FeedbackInput) -> InterviewFeedback:
    if not visible_record(db, Interview, interview_id):
        raise HTTPException(404, "Interview not found")
    feedback = InterviewFeedback(interview_id=interview_id, **payload.model_dump())
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback
