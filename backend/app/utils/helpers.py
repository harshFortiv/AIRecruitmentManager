import json
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from ..core.config import DEMO_MODE
from ..models.entities import Application, Candidate, Interview, Job
from .datetime import utcnow


def visible_records(db: Session, model: Any):
    query = db.query(model)
    return query if DEMO_MODE else query.filter(model.is_demo.is_(False))


def visible_record(db: Session, model: Any, record_id: int):
    return visible_records(db, model).filter(model.id == record_id).first()


def serialize(item: Any, fields: list[str]) -> dict[str, Any]:
    result = {field: getattr(item, field) for field in fields}
    for key in ("skills", "matched_skills", "missing_skills"):
        if key in result:
            try:
                result[key] = json.loads(result[key] or "[]")
            except json.JSONDecodeError:
                result[key] = []
    for key, value in result.items():
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result


def parse_text(value: str) -> list[str]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return [part.strip() for part in value.split(",") if part.strip()]


def candidate_json(c: Candidate) -> dict[str, Any]:
    data = serialize(c, ["id", "name", "email", "phone", "location", "title", "experience", "skills", "education", "experience_summary", "resume_path", "created_at"])
    data["application_count"] = sum(1 for app in c.applications if DEMO_MODE or not app.is_demo)
    data["documents"] = [
        {"id": item.id, "filename": item.original_filename, "content_type": item.content_type, "size_bytes": item.size_bytes, "uploaded_at": item.uploaded_at.isoformat()}
        for item in c.documents
    ]
    return data


def job_json(j: Job) -> dict[str, Any]:
    data = serialize(j, ["id", "title", "department", "location", "type", "description", "skills", "qualifications", "experience_min", "vacancies", "status", "created_at"])
    data["applicant_count"] = sum(1 for app in j.applications if DEMO_MODE or not app.is_demo)
    return data


def application_json(a: Application) -> dict[str, Any]:
    data = serialize(a, ["id", "candidate_id", "job_id", "status", "notes", "applied_at"])
    data["candidate"] = {"id": a.candidate.id, "name": a.candidate.name, "email": a.candidate.email, "title": a.candidate.title}
    data["job"] = {"id": a.job.id, "title": a.job.title, "department": a.job.department}
    data["latest_screening"] = serialize(a.screenings[-1], ["score", "matched_skills", "missing_skills", "explanation", "recommendation"]) if a.screenings else None
    data["status_history"] = [
        serialize(event, ["id", "status", "changed_at", "note"]) for event in a.status_history
    ]
    return data


def interview_json(i: Interview):
    return {
        "id": i.id, "application_id": i.application_id, "interviewer": i.interviewer,
        "scheduled_at": i.scheduled_at.isoformat(), "status": i.status, "meeting_url": i.meeting_url, "notes": i.notes,
        "candidate": i.application.candidate.name, "job": i.application.job.title,
        "candidate_id": i.application.candidate.id, "job_id": i.application.job.id,
        "feedback": [serialize(f, ["id", "rating", "comments", "recommendation", "created_at"]) for f in i.feedback],
    }
