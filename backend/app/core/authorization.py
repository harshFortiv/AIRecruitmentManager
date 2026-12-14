from fastapi import Depends, HTTPException, status

from ..core.dependencies import current_user
from ..models.entities import User


def _normalized_role(role: str) -> str:
    return role.strip().casefold()


def require_admin(user: User = Depends(current_user)) -> User:
    if _normalized_role(user.role) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator permission is required.",
        )
    return user


def require_recruiter(user: User = Depends(current_user)) -> User:
    if _normalized_role(user.role) not in {"admin", "recruiter"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recruiter permission is required.",
        )
    return user
