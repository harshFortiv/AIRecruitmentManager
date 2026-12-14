import json
import logging
import os
from datetime import timedelta

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ..core.config import DEMO_MODE
from ..core.security import hash_password
from ..database.connection import Base, SessionLocal, engine
from ..models.entities import (Application, Candidate, EmailTemplate, Interview, Job, Question, User)
from ..utils.helpers import utcnow

logger = logging.getLogger(__name__)


def seed_data(db: Session) -> None:
    demo_admin_password = os.getenv("DEMO_ADMIN_PASSWORD", "")
    if demo_admin_password and not db.query(User).filter_by(email="admin@fortivsolutions.com").first():
        if len(demo_admin_password) < 12:
            raise RuntimeError("DEMO_ADMIN_PASSWORD must contain at least 12 characters.")
        db.add(User(
            name="Fortiv Demo Admin",
            email="admin@fortivsolutions.com",
            password_hash=hash_password(demo_admin_password),
            role="admin",
            is_demo=True,
        ))
    if db.query(Job).count() == 0:
        jobs = [
            Job(title="Senior Product Designer", department="Design", location="Remote", type="Full-time", description="Own end-to-end product experiences from discovery through delivery.", skills=json.dumps(["Figma", "Design Systems", "Research", "Prototyping"]), experience_min=5, is_demo=True),
            Job(title="Frontend Engineer", department="Engineering", location="Austin, TX", type="Full-time", description="Build accessible, performant web applications with our product team.", skills=json.dumps(["React", "TypeScript", "CSS", "Testing"]), experience_min=3, is_demo=True),
            Job(title="People Operations Partner", department="People", location="Hybrid", type="Full-time", description="Help build thoughtful employee experiences as we scale.", skills=json.dumps(["HR", "Employee Relations", "People Analytics"]), experience_min=4, is_demo=True),
        ]
        candidates = [
            Candidate(name="Olivia Rhye", email="olivia.rhye@email.com", phone="+1 415 555 0138", location="San Francisco, CA", title="Product Designer", experience=6, skills=json.dumps(["Figma", "Design Systems", "Research", "Prototyping"]), is_demo=True),
            Candidate(name="Phoenix Baker", email="phoenix.baker@email.com", phone="+1 512 555 0181", location="Austin, TX", title="Frontend Developer", experience=4, skills=json.dumps(["React", "TypeScript", "CSS", "Testing"]), is_demo=True),
            Candidate(name="Lana Steiner", email="lana.steiner@email.com", phone="+1 206 555 0119", location="Seattle, WA", title="People Partner", experience=5, skills=json.dumps(["HR", "Employee Relations", "People Analytics"]), is_demo=True),
            Candidate(name="Demi Wilkinson", email="demi.wilkinson@email.com", phone="+1 312 555 0146", location="Chicago, IL", title="UX Designer", experience=3, skills=json.dumps(["Figma", "Research", "Prototyping"]), is_demo=True),
        ]
        db.add_all(jobs + candidates)
        db.flush()
        apps = [
            Application(candidate_id=candidates[0].id, job_id=jobs[0].id, status="Interview", is_demo=True),
            Application(candidate_id=candidates[1].id, job_id=jobs[1].id, status="Screening", is_demo=True),
            Application(candidate_id=candidates[2].id, job_id=jobs[2].id, status="New", is_demo=True),
            Application(candidate_id=candidates[3].id, job_id=jobs[0].id, status="Review", is_demo=True),
        ]
        db.add_all(apps)
        db.flush()
        db.add(Interview(application_id=apps[0].id, interviewer="Sarah Chen", scheduled_at=utcnow() + timedelta(days=1, hours=2), is_demo=True))
        db.add_all([
            Question(text="How do you build and maintain a scalable design system?", category="Technical", role="Product Designer", difficulty="Medium", evaluation_criteria="Systems thinking, collaboration, adoption.", is_demo=True),
            Question(text="Tell me about a time you navigated an ambiguous product problem.", category="Behavioral", role="Any role", difficulty="Medium", evaluation_criteria="Structured thinking, ownership, measurable impact.", is_demo=True),
        ])
        db.add_all([
            EmailTemplate(name="Application received", category="Acknowledgement", subject="We received your application for {{job_title}}", body="Hi {{candidate_name}},\n\nThank you for applying to {{job_title}} at Fortiv Solutions. Our team will be in touch soon.\n\nBest,\nTalent Team", is_demo=True),
            EmailTemplate(name="Interview invitation", category="Interview", subject="Let's talk about {{job_title}}", body="Hi {{candidate_name}},\n\nWe'd love to meet you. Please choose a time that works for you.\n\nBest,\nTalent Team", is_demo=True),
        ])
    db.commit()


def _log_initialization_failure(
    operation: str,
    exc: SQLAlchemyError,
    table: str | None = None,
    column: str | None = None,
) -> None:
    original = getattr(exc, "orig", exc)
    diagnostic = getattr(original, "diag", None)
    sqlstate = getattr(diagnostic, "sqlstate", None) or getattr(original, "sqlstate", None)
    message = getattr(diagnostic, "message_primary", None) or type(original).__name__
    logger.error(
        "Database initialization statement failed: operation=%s table=%s column=%s "
        "SQLSTATE=%s message=%s",
        operation,
        table or "-",
        column or "-",
        sqlstate or "-",
        message,
    )


def _prepare_schema() -> None:
    if engine.dialect.name == "sqlite":
        try:
            Base.metadata.create_all(bind=engine)
        except SQLAlchemyError as exc:
            _log_initialization_failure("Base.metadata.create_all", exc)
            raise
        return

    if engine.dialect.name != "postgresql":
        raise RuntimeError(f"Unsupported database dialect: {engine.dialect.name}")

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    if not existing_tables:
        try:
            Base.metadata.create_all(bind=engine)
        except SQLAlchemyError as exc:
            _log_initialization_failure("Base.metadata.create_all", exc)
            raise
        return

    missing_schema = []
    for table_name, table in Base.metadata.tables.items():
        if table_name not in existing_tables:
            missing_schema.append(f"{table_name} (table)")
            continue
        existing_columns = {column["name"] for column in inspector.get_columns(table_name)}
        missing_schema.extend(
            f"{table_name}.{column.name}"
            for column in table.columns
            if column.name not in existing_columns
        )
    if missing_schema:
        raise RuntimeError(
            "PostgreSQL schema is incomplete; apply a reviewed migration before startup. "
            f"Missing: {', '.join(missing_schema)}"
        )


def _execute_startup_sql(connection, statement: str, operation: str, table: str, column: str) -> None:
    try:
        connection.execute(text(statement))
    except SQLAlchemyError as exc:
        _log_initialization_failure(operation, exc, table, column)
        raise


def initialize_database() -> None:
    _prepare_schema()
    additions = {
        "candidates": {
            "education": "TEXT NOT NULL DEFAULT ''",
            "experience_summary": "TEXT NOT NULL DEFAULT ''",
            "is_demo": "BOOLEAN NOT NULL DEFAULT FALSE",
        },
        "jobs": {
            "qualifications": "TEXT NOT NULL DEFAULT ''",
            "vacancies": "INTEGER NOT NULL DEFAULT 1",
            "is_demo": "BOOLEAN NOT NULL DEFAULT FALSE",
        },
        "applications": {"notes": "TEXT NOT NULL DEFAULT ''", "is_demo": "BOOLEAN NOT NULL DEFAULT FALSE"},
        "interviews": {"notes": "TEXT NOT NULL DEFAULT ''", "is_demo": "BOOLEAN NOT NULL DEFAULT FALSE"},
        "screening_results": {
            "experience_summary": "TEXT NOT NULL DEFAULT ''",
            "resume_summary": "TEXT NOT NULL DEFAULT ''",
            "education_summary": "TEXT NOT NULL DEFAULT ''",
            "score_breakdown": "TEXT NOT NULL DEFAULT '{}'",
            "input_fingerprint": "VARCHAR(64)",
        },
        "questions": {"is_demo": "BOOLEAN NOT NULL DEFAULT FALSE"},
        "email_templates": {"is_demo": "BOOLEAN NOT NULL DEFAULT FALSE"},
        "users": {"is_demo": "BOOLEAN NOT NULL DEFAULT FALSE", "supabase_auth_id": "VARCHAR(36)"},
    }
    with engine.begin() as connection:
        if engine.dialect.name == "sqlite":
            for table_name, columns in additions.items():
                present = {column["name"] for column in inspect(connection).get_columns(table_name)}
                for name, declaration in columns.items():
                    if name not in present:
                        statement = f"ALTER TABLE {table_name} ADD COLUMN {name} {declaration}"
                        _execute_startup_sql(
                            connection,
                            statement,
                            f"ALTER TABLE {table_name} ADD COLUMN {name}",
                            table_name,
                            name,
                        )

        updates = (
            (
                "UPDATE candidates SET is_demo = TRUE WHERE email IN "
                "('olivia.rhye@email.com', 'phoenix.baker@email.com', 'lana.steiner@email.com', 'demi.wilkinson@email.com')",
                "UPDATE candidates SET is_demo = TRUE WHERE <redacted>",
                "candidates",
            ),
            (
                "UPDATE jobs SET is_demo = TRUE WHERE title IN "
                "('Senior Product Designer', 'Frontend Engineer', 'People Operations Partner')",
                "UPDATE jobs SET is_demo = TRUE WHERE <redacted>",
                "jobs",
            ),
            (
                "UPDATE applications SET is_demo = TRUE WHERE candidate_id IN "
                "(SELECT id FROM candidates WHERE is_demo = TRUE) OR job_id IN "
                "(SELECT id FROM jobs WHERE is_demo = TRUE)",
                "UPDATE applications SET is_demo = TRUE WHERE <redacted>",
                "applications",
            ),
            (
                "UPDATE interviews SET is_demo = TRUE WHERE application_id IN "
                "(SELECT id FROM applications WHERE is_demo = TRUE)",
                "UPDATE interviews SET is_demo = TRUE WHERE <redacted>",
                "interviews",
            ),
            (
                "UPDATE questions SET is_demo = TRUE WHERE text IN "
                "('How do you build and maintain a scalable design system?', "
                "'Tell me about a time you navigated an ambiguous product problem.')",
                "UPDATE questions SET is_demo = TRUE WHERE <redacted>",
                "questions",
            ),
            (
                "UPDATE email_templates SET is_demo = TRUE WHERE name IN "
                "('Application received', 'Interview invitation')",
                "UPDATE email_templates SET is_demo = TRUE WHERE <redacted>",
                "email_templates",
            ),
            (
                "UPDATE users SET is_demo = TRUE WHERE email = 'admin@fortivsolutions.com'",
                "UPDATE users SET is_demo = TRUE WHERE <redacted>",
                "users",
            ),
        )
        for statement, operation, table_name in updates:
            _execute_startup_sql(connection, statement, operation, table_name, "is_demo")
