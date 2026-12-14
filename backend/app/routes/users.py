from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..core.authorization import require_admin
from ..core.security import hash_password
from ..database.connection import get_db
from ..models.entities import User
from ..schemas.contracts import UserCreateInput, UserRoleInput
from ..utils.helpers import visible_records

router = APIRouter(prefix="/api")


def _public_user(user: User) -> dict[str, int | str]:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
    }


@router.get("/users", dependencies=[Depends(require_admin)])
def list_users(db: Session = Depends(get_db)):
    users = visible_records(db, User).order_by(User.id.asc()).all()
    return [_public_user(user) for user in users]


@router.post("/users", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_user(payload: UserCreateInput, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(409, "This email address already exists in the workspace.")

    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role.lower(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _public_user(user)


@router.patch("/users/{user_id}/role", dependencies=[Depends(require_admin)])
def update_user_role(user_id: int, payload: UserRoleInput, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found.")

    new_role = payload.role.lower()
    if user.role.casefold() == "admin" and new_role != "admin":
        admin_count = db.query(User).filter(func.lower(User.role) == "admin").count()
        if admin_count <= 1:
            raise HTTPException(409, "The last administrator cannot be demoted.")

    user.role = new_role
    db.commit()
    db.refresh(user)
    return _public_user(user)
