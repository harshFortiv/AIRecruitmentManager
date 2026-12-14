import os
from math import isfinite
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[3]
load_dotenv(BASE_DIR / ".env", override=False)

# Database
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'recruitment.db').as_posix()}",
)

# Authentication
JWT_SECRET = os.getenv("JWT_SECRET", "")
ALGORITHM = os.getenv("ALGORITHM", "HS256").upper()
JWT_ISSUER = "fortiv-recruitment-api"
JWT_AUDIENCE = os.getenv("JWT_AUDIENCE", "fortiv-recruitment-api")

if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be configured with at least 32 characters.")
if ALGORITHM != "HS256":
    raise RuntimeError("ALGORITHM must be HS256.")
if not JWT_AUDIENCE.strip():
    raise RuntimeError("JWT_AUDIENCE must not be empty.")


def _positive_int_setting(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a positive integer.") from exc
    if value < 1:
        raise RuntimeError(f"{name} must be a positive integer.")
    return value


AUTH_LOGIN_MAX_ATTEMPTS = _positive_int_setting("AUTH_LOGIN_MAX_ATTEMPTS", 5)
AUTH_LOGIN_IP_MAX_ATTEMPTS = _positive_int_setting("AUTH_LOGIN_IP_MAX_ATTEMPTS", 30)
AUTH_LOGIN_WINDOW_SECONDS = _positive_int_setting("AUTH_LOGIN_WINDOW_SECONDS", 300)
AUTH_LOGIN_BLOCK_SECONDS = _positive_int_setting("AUTH_LOGIN_BLOCK_SECONDS", 60)
GEMINI_TIMEOUT_SECONDS = _positive_int_setting("GEMINI_TIMEOUT_SECONDS", 60)

def _screening_weight(name: str, default: float) -> float:
    setting = f"SCREENING_WEIGHT_{name.upper()}"
    try:
        value = float(os.getenv(setting, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"{setting} must be a non-negative number.") from exc
    if not isfinite(value) or value < 0:
        raise RuntimeError(f"{setting} must be a finite non-negative number.")
    return value


SCREENING_WEIGHTS = {
    "skills": _screening_weight("skills", 0.50),
    "experience": _screening_weight("experience", 0.25),
    "education": _screening_weight("education", 0.10),
    "description": _screening_weight("description", 0.15),
}
if sum(SCREENING_WEIGHTS.values()) <= 0:
    raise RuntimeError("At least one screening weight must be greater than zero.")

# Application settings
DEMO_MODE = os.getenv("DEMO_MODE", os.getenv("DEMO_SEED", "false")).lower() == "true"
PUBLIC_REGISTRATION_ENABLED = os.getenv("PUBLIC_REGISTRATION_ENABLED", "false").lower() == "true"

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
if not UPLOAD_DIR.is_absolute():
    UPLOAD_DIR = BASE_DIR / UPLOAD_DIR

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

# Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL", "")

SUPABASE_PUBLISHABLE_KEY = (
    os.getenv("SUPABASE_PUBLISHABLE_KEY")
    or os.getenv("SUPABASE_ANON_KEY", "")
)

SUPABASE_SERVICE_ROLE_KEY = os.getenv(
    "SUPABASE_SERVICE_ROLE_KEY",
    ""
)

SUPABASE_RESUME_BUCKET = os.getenv(
    "SUPABASE_RESUME_BUCKET",
    "candidate-resumes",
)
