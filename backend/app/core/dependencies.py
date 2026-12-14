from fastapi import Depends, HTTPException

from ..models.entities import User
from .auth import get_current_user
from .config import DEMO_MODE


def current_user(user: User = Depends(get_current_user)) -> User:
    if user.is_demo and not DEMO_MODE:
        raise HTTPException(
            status_code=403,
            detail="Demo users are disabled.",
        )
    return user