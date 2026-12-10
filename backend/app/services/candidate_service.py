import json

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models.entities import Candidate
from ..schemas.contracts import CandidateInput, CandidatePatchInput
from ..utils.helpers import visible_record, visible_records


def create_candidate(db: Session, payload: CandidateInput) -> Candidate:
    if payload.email and visible_records(db, Candidate).filter(func.lower(Candidate.email) == payload.email.lower()).first():
        raise HTTPException(409, "A candidate with this email already exists")
    candidate = Candidate(**{**payload.model_dump(exclude={"skills"}), "skills": json.dumps(payload.skills)})
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate


def update_candidate(db: Session, candidate_id: int, payload: CandidatePatchInput) -> Candidate:
    candidate = visible_record(db, Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    changes = payload.model_dump(exclude_unset=True)
    email = changes.get("email")
    if email and visible_records(db, Candidate).filter(
        func.lower(Candidate.email) == email.lower(),
        Candidate.id != candidate_id,
    ).first():
        raise HTTPException(409, "A candidate with this email already exists")
    for key, value in changes.items():
        if value is not None:
            setattr(candidate, key, json.dumps(value) if key == "skills" else value)
    db.commit()
    db.refresh(candidate)
    return candidate


def delete_candidate(db: Session, candidate_id: int) -> list[str | None]:
    candidate = visible_record(db, Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    paths = [candidate.resume_path, *(document.stored_path for document in candidate.documents)]
    db.delete(candidate)
    db.commit()
    return paths
