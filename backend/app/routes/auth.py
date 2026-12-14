from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from ..core.config import (
    AUTH_LOGIN_BLOCK_SECONDS,
    AUTH_LOGIN_IP_MAX_ATTEMPTS,
    AUTH_LOGIN_MAX_ATTEMPTS,
    AUTH_LOGIN_WINDOW_SECONDS,
)
from ..core.dependencies import current_user
from ..core.config import PUBLIC_REGISTRATION_ENABLED
from ..core.login_rate_limit import LoginRateLimiter
from ..core.security import hash_password, issue_token, verify_password
from ..database.connection import get_db
from ..models.entities import User
from ..schemas.contracts import LoginInput, SetupInput
from ..utils.helpers import visible_records
router = APIRouter(prefix="/api")
login_rate_limiter = LoginRateLimiter(
    max_email_attempts=AUTH_LOGIN_MAX_ATTEMPTS,
    max_ip_attempts=AUTH_LOGIN_IP_MAX_ATTEMPTS,
    window_seconds=AUTH_LOGIN_WINDOW_SECONDS,
    block_seconds=AUTH_LOGIN_BLOCK_SECONDS,
)


@router.get("/auth/setup-status")
def setup_status(db: Session = Depends(get_db)):
    return {
        "setup_required": visible_records(db, User).count() == 0,
        "registration_enabled": PUBLIC_REGISTRATION_ENABLED,
    }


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
    if not PUBLIC_REGISTRATION_ENABLED:
        raise HTTPException(403, "Account registration is disabled.")
    email = str(payload.email).lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(409, "This email address already exists in the workspace.")
    user = User(name=payload.name.strip(), email=email, password_hash=hash_password(payload.password), role="recruiter")
    db.add(user)
    db.commit()
    db.refresh(user)
    return issue_token(user)


@router.post("/auth/login")
def login(payload: LoginInput, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    retry_after = login_rate_limiter.retry_after(payload.email, client_ip)
    if retry_after:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed sign-in attempts. Try again shortly.",
            headers={"Retry-After": str(retry_after)},
        )

    user = visible_records(db, User).filter(func.lower(User.email) == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        login_rate_limiter.record_failure(payload.email, client_ip)
        raise HTTPException(401, "Incorrect email or password")
    login_rate_limiter.record_success(payload.email)
    return issue_token(user)


@router.get("/auth/me")
def authenticated_user(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}
