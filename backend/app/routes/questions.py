from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.authorization import require_recruiter
from ..ai.gemini_client import gemini_json
from ..ai.prompts import job_question_prompt
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Job, Question
from ..schemas.contracts import AIQuestionResponse, QuestionBatchInput, QuestionGenerationInput, QuestionInput
from ..utils.helpers import parse_text, serialize, visible_record, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
@router.get("/questions")
def list_questions(db: Session = Depends(get_db)):
    return [serialize(q, ["id", "text", "category", "role", "difficulty", "expected_answer", "evaluation_criteria"]) for q in visible_records(db, Question).order_by(Question.id.desc()).all()]


@router.post("/questions", dependencies=[Depends(require_recruiter)])
def create_question(payload: QuestionInput, db: Session = Depends(get_db)):
    question = Question(**payload.model_dump())
    db.add(question)
    db.commit()
    db.refresh(question)
    return serialize(question, ["id", "text", "category", "role", "difficulty", "expected_answer", "evaluation_criteria"])


@router.post("/questions/batch", dependencies=[Depends(require_recruiter)])
def create_questions_batch(payload: QuestionBatchInput, db: Session = Depends(get_db)):
    questions = [Question(**item.model_dump()) for item in payload.questions]
    db.add_all(questions)
    db.commit()
    return [
        serialize(question, ["id", "text", "category", "role", "difficulty", "expected_answer", "evaluation_criteria"])
        for question in questions
    ]


@router.patch("/questions/{question_id}", dependencies=[Depends(require_recruiter)])
def update_question(question_id: int, payload: QuestionInput, db: Session = Depends(get_db)):
    question = visible_record(db, Question, question_id)
    if not question:
        raise HTTPException(404, "Question not found")
    for key, value in payload.model_dump().items():
        setattr(question, key, value)
    db.commit()
    db.refresh(question)
    return serialize(question, ["id", "text", "category", "role", "difficulty", "expected_answer", "evaluation_criteria"])


@router.delete("/questions/{question_id}", dependencies=[Depends(require_recruiter)])
def delete_question(question_id: int, db: Session = Depends(get_db)):
    question = visible_record(db, Question, question_id)
    if not question:
        raise HTTPException(404, "Question not found")
    db.delete(question)
    db.commit()
    return {"deleted": True}


@router.post("/jobs/{job_id}/generate-questions", dependencies=[Depends(require_recruiter)])
def generate_job_questions(job_id: int, payload: QuestionGenerationInput, db: Session = Depends(get_db)):
    job = visible_record(db, Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if not job.description.strip() and not parse_text(job.skills):
        raise HTTPException(422, "Add a job description or required skills before generating questions.")
    try:
        result = AIQuestionResponse.model_validate(
            gemini_json(job_question_prompt(job, payload.category, payload.difficulty, payload.count))
        )
    except Exception as exc:
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(502, "AI question generation returned an invalid response.") from exc
    return {
        "job_id": job.id,
        "role": job.title,
        "category": payload.category,
        "difficulty": payload.difficulty,
        "questions": [question.model_dump() for question in result.questions],
    }
