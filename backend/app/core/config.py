from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./fortiv.db")
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-before-deployment")
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
DEMO_MODE = os.getenv("DEMO_SEED", "").strip().lower() == "true"
ALGORITHM = "HS256"
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
