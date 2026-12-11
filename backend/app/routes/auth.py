from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..core.dependencies import current_user
from ..core.security import hash_password, issue_token, verify_password
from ..database.connection import get_db
from ..models.entities import User
from ..schemas.contracts import LoginInput, SetupInput
from ..utils.helpers import visible_records
router = APIRouter(prefix="/api")
@router.get("/auth/setup-status")
def setup_status(db: Session = Depends(get_db)):
    return {"setup_required": visible_records(db, User).count() == 0}


@router.post("/auth/setup")
def setup(payload: SetupInput, db: Session = Depends(get_db)):
    if visible_records(db, User).count():
        raise HTTPException(409, "Workspace setup has already been completed.")
    email = str(payload.email).lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(409, "This email address already exists in the workspace.")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), role="admin")
    db.add(user)
    db.commit()
    db.refresh(user)
    return issue_token(user)


@router.post("/auth/register")
def register(payload: SetupInput, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(409, "This email address already exists in the workspace.")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), role="recruiter")
    db.add(user)
    db.commit()
    db.refresh(user)
    return issue_token(user)


@router.post("/auth/login")
def login(payload: LoginInput, db: Session = Depends(get_db)):
    user = visible_records(db, User).filter(func.lower(User.email) == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return issue_token(user)


@router.get("/auth/me")
def authenticated_user(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}
