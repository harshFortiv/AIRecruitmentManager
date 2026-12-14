from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import User
from ..utils.helpers import visible_records

router = APIRouter(prefix="/api")


@router.get("/auth/setup-status")
def setup_status(db: Session = Depends(get_db)):
    # Accounts are provisioned in Supabase Auth and linked to existing local profiles.
    return {"setup_required": False, "registration_enabled": False, "provider": "supabase"}


@router.post("/auth/setup", status_code=status.HTTP_410_GONE)
def disabled_setup():
    raise HTTPException(410, "Workspace setup is managed through Supabase Auth and the administrator provisioning workflow.")


@router.post("/auth/register", status_code=status.HTTP_403_FORBIDDEN)
def disabled_registration():
    raise HTTPException(403, "Public registration is disabled. Contact a Fortiv administrator.")


@router.post("/auth/login", status_code=status.HTTP_410_GONE)
def disabled_local_login():
    raise HTTPException(410, "Local password login has been replaced by Supabase Auth. Sign in through the frontend.")


@router.get("/auth/me")
def authenticated_user(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}
