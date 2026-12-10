import json
from datetime import timedelta

from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from ..core.config import DEMO_MODE
from ..core.security import hash_password
from ..database.connection import Base, SessionLocal, engine
from ..models.entities import (Application, Candidate, EmailTemplate, Interview, Job, Question, User)
from ..utils.helpers import utcnow

def seed_data(db: Session) -> None:
    if not db.query(User).filter_by(email="admin@fortivsolutions.com").first():
        db.add(User(name="Fortiv Admin", email="admin@fortivsolutions.com", password_hash=hash_password("Fortiv123!"), role="admin", is_demo=True))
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


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    additions = {
        "candidates": {
            "education": "TEXT NOT NULL DEFAULT ''",
            "experience_summary": "TEXT NOT NULL DEFAULT ''",
            "is_demo": "BOOLEAN NOT NULL DEFAULT 0",
        },
        "jobs": {"qualifications": "TEXT NOT NULL DEFAULT ''", "is_demo": "BOOLEAN NOT NULL DEFAULT 0"},
        "applications": {"notes": "TEXT NOT NULL DEFAULT ''", "is_demo": "BOOLEAN NOT NULL DEFAULT 0"},
        "interviews": {"notes": "TEXT NOT NULL DEFAULT ''", "is_demo": "BOOLEAN NOT NULL DEFAULT 0"},
        "screening_results": {"experience_summary": "TEXT NOT NULL DEFAULT ''"},
        "questions": {"is_demo": "BOOLEAN NOT NULL DEFAULT 0"},
        "email_templates": {"is_demo": "BOOLEAN NOT NULL DEFAULT 0"},
        "users": {"is_demo": "BOOLEAN NOT NULL DEFAULT 0"},
    }
    with engine.begin() as connection:
        for table_name, columns in additions.items():
            present = {column["name"] for column in inspect(connection).get_columns(table_name)}
            for name, declaration in columns.items():
                if name not in present:
                    connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {name} {declaration}"))
        connection.execute(text(
            "UPDATE candidates SET is_demo = 1 WHERE email IN "
            "('olivia.rhye@email.com', 'phoenix.baker@email.com', 'lana.steiner@email.com', 'demi.wilkinson@email.com')"
        ))
        connection.execute(text(
            "UPDATE jobs SET is_demo = 1 WHERE title IN "
            "('Senior Product Designer', 'Frontend Engineer', 'People Operations Partner')"
        ))
        connection.execute(text(
            "UPDATE applications SET is_demo = 1 WHERE candidate_id IN "
            "(SELECT id FROM candidates WHERE is_demo = 1) OR job_id IN (SELECT id FROM jobs WHERE is_demo = 1)"
        ))
        connection.execute(text(
            "UPDATE interviews SET is_demo = 1 WHERE application_id IN "
            "(SELECT id FROM applications WHERE is_demo = 1)"
        ))
        connection.execute(text(
            "UPDATE questions SET is_demo = 1 WHERE text IN "
            "('How do you build and maintain a scalable design system?', "
            "'Tell me about a time you navigated an ambiguous product problem.')"
        ))
        connection.execute(text(
            "UPDATE email_templates SET is_demo = 1 WHERE name IN "
            "('Application received', 'Interview invitation')"
        ))
        connection.execute(text(
            "UPDATE users SET is_demo = 1 WHERE email = 'admin@fortivsolutions.com'"
        ))
