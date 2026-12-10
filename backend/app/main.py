from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import CORS_ORIGINS, DEMO_MODE
from .database.connection import SessionLocal
from .database.init_db import initialize_database, seed_data
from .models.entities import (
    Application, ApplicationStatusEvent, Candidate, CandidateDocument, EmailDraft,
    EmailTemplate, Interview, InterviewFeedback, Job, Question, ScreeningResult, User,
)
from .routes import auth, dashboard, candidates, jobs, applications, screening, questions, interviews, emails, ai

initialize_database()
with SessionLocal() as _db:
    if DEMO_MODE:
        seed_data(_db)

app = FastAPI(title="Fortiv Solutions ATS", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Fortiv Solutions ATS"}

for route_module in (auth, dashboard, candidates, jobs, applications, screening, questions, interviews, emails, ai):
    app.include_router(route_module.router)
