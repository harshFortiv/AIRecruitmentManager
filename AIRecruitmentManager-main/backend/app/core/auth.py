from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from supabase import Client, create_client

from ..core.config import SUPABASE_AUTH_PUBLISHABLE_KEY, SUPABASE_URL
from ..database.connection import get_db
from ..models.entities import User


bearer_scheme = HTTPBearer(auto_error=False)
_auth_client: Client | None = None


def _get_auth_client() -> Client:
    global _auth_client
    if not SUPABASE_URL or not SUPABASE_AUTH_PUBLISHABLE_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is not configured on the server.",
        )
    if _auth_client is None:
        _auth_client = create_client(SUPABASE_URL, SUPABASE_AUTH_PUBLISHABLE_KEY)
    return _auth_client


def verify_supabase_access_token(access_token: str) -> tuple[str, str]:
    """Validate a bearer token with Supabase Auth and return (Auth UUID, email)."""
    try:
        response = _get_auth_client().auth.get_user(access_token)
        auth_user = response.user
        if auth_user is None or not auth_user.id or not auth_user.email:
            raise ValueError("Supabase did not return an authenticated user.")
        return str(auth_user.id), str(auth_user.email).strip().lower()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Supabase session.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer access token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    auth_id, email = verify_supabase_access_token(credentials.credentials)
    user = db.query(User).filter(User.supabase_auth_id == auth_id).first()
    if user is None:
        # Do not auto-provision from an arbitrary valid Auth token. Only pre-linked users
        # may access this internal recruitment workspace.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your Supabase account is not linked to a Fortiv workspace user. Contact an administrator.",
        )
    if user.email.strip().lower() != email:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account identity mismatch.")
    return user
