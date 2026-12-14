from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..core.authorization import require_recruiter
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..services.recruitment_assistant import answer_recruitment_query
from ..schemas.contracts import AIInput

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])

@router.post("/ai/ask", dependencies=[Depends(require_recruiter)])
def ask_ai(payload: AIInput, db: Session = Depends(get_db)):
    return answer_recruitment_query(payload, db)
