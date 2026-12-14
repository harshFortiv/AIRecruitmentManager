from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from .core.config import CORS_ORIGINS, DEMO_MODE
from .database.connection import (
    DatabaseConnectionError,
    SessionLocal,
    check_database_connection,
    database_error_message,
)
from .database.init_db import initialize_database, seed_data
from .models.entities import (
    Application, ApplicationStatusEvent, Candidate, CandidateDocument, EmailDraft,
    EmailTemplate, Interview, InterviewFeedback, Job, Question, ScreeningResult, User,
)
from .routes import auth, dashboard, candidates, jobs, applications, screening, questions, interviews, emails, ai, users

@asynccontextmanager
async def lifespan(_app: FastAPI):
    check_database_connection()
    try:
        initialize_database()
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(database_error_message(exc, "initialization")) from None
    if DEMO_MODE:
        with SessionLocal() as db:
            seed_data(db)
    yield


app = FastAPI(title="Fortiv Solutions ATS", version="1.0.0", lifespan=lifespan)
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


@app.get("/api/health/database")
def database_health():
    try:
        check_database_connection()
    except DatabaseConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    return {"status": "ok", "database": "connected"}


for route_module in (auth, dashboard, candidates, jobs, applications, screening, questions, interviews, emails, ai, users):
    app.include_router(route_module.router)
