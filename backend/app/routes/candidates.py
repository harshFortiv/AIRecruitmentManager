import json
import logging
import mimetypes
import re
import secrets
from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from ..ai.cv_parser import extract_resume, extract_resume_profile
from ..core.authorization import require_recruiter
from ..core.config import DEMO_MODE, UPLOAD_DIR
from ..core.supabase import (
    SupabaseConfigurationError,
    create_resume_signed_url,
    delete_resume,
    upload_resume as upload_resume_to_storage,
)
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import Candidate, CandidateDocument, User
from ..schemas.contracts import CandidateInput, CandidatePatchInput
from ..services.candidate_service import (
    create_candidate as create_candidate_record,
    delete_candidate as delete_candidate_record,
    update_candidate as update_candidate_record,
)
from ..utils.helpers import application_json, candidate_json, parse_text, visible_record, visible_records
from storage3.exceptions import StorageApiError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
@router.get("/candidates")
def list_candidates(
    search: str = "",
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    query = visible_records(db, Candidate)
    if search.strip():
        like = f"%{search.strip()}%"
        query = query.filter(or_(Candidate.name.ilike(like), Candidate.email.ilike(like), Candidate.title.ilike(like), Candidate.location.ilike(like), Candidate.skills.ilike(like)))
    candidates = [candidate_json(c) for c in query.order_by(Candidate.created_at.desc()).all()]
    if user.role.casefold() == "viewer":
        for candidate in candidates:
            candidate["resume_path"] = None
            candidate["documents"] = []
    return candidates


@router.post("/candidates", dependencies=[Depends(require_recruiter)])
def create_candidate(payload: CandidateInput, db: Session = Depends(get_db)):
    return candidate_json(create_candidate_record(db, payload))


@router.post("/candidates/parse-resume", dependencies=[Depends(require_recruiter)])
async def parse_candidate_resume(file: UploadFile = File(...)):
    raw = await file.read(10 * 1024 * 1024 + 1)
    resume_text = extract_resume(file.filename or "", raw)
    return {**extract_resume_profile(resume_text), "resume_text": resume_text[:6000]}


@router.post("/candidates/from-resume", dependencies=[Depends(require_recruiter)])
async def create_candidate_from_resume(
    candidate: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        candidate_json_payload = json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise HTTPException(422, "Candidate details are invalid.") from exc
    try:
        payload = CandidateInput.model_validate(candidate_json_payload)
    except Exception as exc:
        raise HTTPException(422, "Candidate details are invalid.") from exc
    raw = await file.read(10 * 1024 * 1024 + 1)
    resume_text = extract_resume(file.filename or "", raw)
    profile = extract_resume_profile(resume_text)
    email = payload.email or profile["email"]
    if email and visible_records(db, Candidate).filter(func.lower(Candidate.email) == email.lower()).first():
        raise HTTPException(409, "A candidate with this email already exists.")
    if not raw or len(raw) > 10 * 1024 * 1024:
        raise HTTPException(400, "Resume must be between 1 byte and 10 MB.")

    filename = Path(file.filename or "resume.pdf").name

    candidate_record = Candidate(
        name=payload.name.strip() or profile["name"] or Path(filename).stem,
        email=email,
        phone=payload.phone or profile["phone"],
        location=payload.location,
        title=payload.title,
        experience=payload.experience or profile["experience"],
        skills=json.dumps(list(dict.fromkeys(payload.skills + profile["skills"]))),
        education=payload.education or profile["education"],
        experience_summary=payload.experience_summary or profile["experience_summary"],
        resume_text=resume_text,
    )

    storage_path = None

    try:
        # Flush obtains the candidate ID without committing the record.
        db.add(candidate_record)
        db.flush()

        # Store the actual resume in the private Supabase bucket.
        storage_path = upload_resume_to_storage(
            file_bytes=raw,
            original_filename=filename,
            candidate_id=str(candidate_record.id),
            content_type=file.content_type or "application/octet-stream",
        )

        candidate_record.resume_path = storage_path

        # Save candidate details and Supabase object path together.
        db.commit()
        db.refresh(candidate_record)

    except Exception:
        db.rollback()

        # Remove uploaded file if the database operation fails.
        if storage_path:
            try:
                delete_resume(storage_path)
            except Exception:
                pass

        raise

    return candidate_json(candidate_record)


@router.get("/candidates/{candidate_id}")
def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    candidate = visible_record(db, Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    data = candidate_json(candidate)
    data["resume_text"] = "" if user.role.casefold() == "viewer" else candidate.resume_text
    if user.role.casefold() == "viewer":
        data["resume_path"] = None
        data["documents"] = []
    data["applications"] = [application_json(a) for a in candidate.applications if DEMO_MODE or not a.is_demo]
    return data


@router.get("/candidates/{candidate_id}/resume", dependencies=[Depends(require_recruiter)])
def get_candidate_resume(candidate_id: int, db: Session = Depends(get_db)):
    candidate = visible_record(db, Candidate, candidate_id)
    if not candidate or not candidate.resume_path:
        raise HTTPException(404, "Resume not found.")

    storage_prefix = f"{candidate.id}/"
    if candidate.resume_path.startswith(storage_prefix):
        try:
            return {
                "url": create_resume_signed_url(candidate.resume_path, expires_in=300),
                "expires_in": 300,
            }
        except SupabaseConfigurationError as exc:
            raise HTTPException(503, "Resume storage is not configured.") from exc
        except StorageApiError as exc:
            raise HTTPException(502, "Resume storage could not create a secure download link.") from exc

    path = Path(candidate.resume_path).resolve()
    upload_root = UPLOAD_DIR.resolve()
    if not path.is_relative_to(upload_root) or not path.is_file():
        raise HTTPException(404, "Resume file is unavailable.")
    media_type, _ = mimetypes.guess_type(path.name)
    return FileResponse(path, filename=path.name, media_type=media_type or "application/octet-stream")


@router.delete("/candidates/{candidate_id}", dependencies=[Depends(require_recruiter)])
def delete_candidate(candidate_id: int, db: Session = Depends(get_db)):
    paths = delete_candidate_record(db, candidate_id)

    for path in paths:
        if not path:
            continue

        # Supabase Storage object
        if "/" in path and "\\" not in path:
            try:
                delete_resume(path)
            except Exception as exc:
                logger.warning("Supabase resume cleanup failed (%s).", type(exc).__name__)

        # Legacy local file
        else:
            file_path = Path(path)
            if file_path.is_file():
                try:
                    file_path.unlink()
                except OSError as exc:
                    logger.warning("Local resume cleanup failed (%s).", type(exc).__name__)

    return {"deleted": True}


@router.patch("/candidates/{candidate_id}", dependencies=[Depends(require_recruiter)])
def update_candidate(candidate_id: int, payload: CandidatePatchInput, db: Session = Depends(get_db)):
    return candidate_json(update_candidate_record(db, candidate_id, payload))


@router.post("/candidates/{candidate_id}/resume", dependencies=[Depends(require_recruiter)])
async def upload_resume(candidate_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    candidate = visible_record(db, Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")

    raw = await file.read(10 * 1024 * 1024 + 1)
    if not raw or len(raw) > 10 * 1024 * 1024:
        raise HTTPException(400, "Resume must be between 1 byte and 10 MB.")

    filename = Path(file.filename or "resume.pdf").name
    text = extract_resume(filename, raw)
    parsed = extract_resume_profile(text)

    if parsed["email"] and not candidate.email and visible_records(db, Candidate).filter(
        func.lower(Candidate.email) == parsed["email"].lower(),
        Candidate.id != candidate_id,
    ).first():
        raise HTTPException(
            409,
            "The resume email belongs to another candidate. Review the profile before uploading."
        )

    old_path = candidate.resume_path
    new_storage_path = None

    try:
        new_storage_path = upload_resume_to_storage(
            file_bytes=raw,
            original_filename=filename,
            candidate_id=str(candidate_id),
            content_type=file.content_type or "application/octet-stream",
        )

        candidate.resume_path = new_storage_path
        candidate.resume_text = text

        if parsed["email"] and not candidate.email:
            candidate.email = parsed["email"]
        if parsed["phone"] and not candidate.phone:
            candidate.phone = parsed["phone"]

        candidate.skills = json.dumps(
            list(dict.fromkeys(parse_text(candidate.skills) + parsed["skills"]))
        )

        if not candidate.experience:
            candidate.experience = parsed["experience"]
        if not candidate.education:
            candidate.education = parsed["education"]
        if not candidate.experience_summary:
            candidate.experience_summary = parsed["experience_summary"]

        db.commit()
        db.refresh(candidate)

    except Exception:
        db.rollback()

        if new_storage_path:
            try:
                delete_resume(new_storage_path)
            except Exception:
                pass

        raise

    # Clean up the previous resume only after the database update succeeds.
    if old_path and old_path != new_storage_path:
        old_local_path = Path(old_path)

        if old_local_path.is_file():
            try:
                old_local_path.unlink()
            except OSError:
                pass
        elif "/" in old_path and "\\" not in old_path:
            try:
                delete_resume(old_path)
            except Exception:
                pass

    return candidate_json(candidate)


@router.post("/candidates/{candidate_id}/documents", dependencies=[Depends(require_recruiter)])
async def upload_candidate_documents(candidate_id: int, files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    candidate = visible_record(db, Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    if not files or len(files) > 10:
        raise HTTPException(400, "Upload between 1 and 10 supporting files.")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    created: list[CandidateDocument] = []
    written: list[Path] = []
    try:
        for file in files:
            filename = Path(file.filename or "").name
            suffix = Path(filename).suffix.lower()
            raw = await file.read(20 * 1024 * 1024 + 1)
            if len(raw) > 20 * 1024 * 1024:
                raise HTTPException(413, f"{filename} exceeds the 20 MB file limit.")
            if suffix not in {".pdf", ".docx", ".pptx", ".png", ".jpg", ".jpeg", ".txt"}:
                raise HTTPException(415, f"{filename} has an unsupported file type.")
            if suffix == ".pdf" and not raw.startswith(b"%PDF"):
                raise HTTPException(422, f"{filename} is not a valid PDF.")
            if suffix in {".docx", ".pptx"} and not raw.startswith(b"PK"):
                raise HTTPException(422, f"{filename} is not a valid Office document.")
            if suffix == ".png" and not raw.startswith(b"\x89PNG\r\n\x1a\n"):
                raise HTTPException(422, f"{filename} is not a valid PNG image.")
            if suffix in {".jpg", ".jpeg"} and not raw.startswith(b"\xff\xd8"):
                raise HTTPException(422, f"{filename} is not a valid JPEG image.")
            safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
            path = UPLOAD_DIR / f"{candidate_id}_{secrets.token_hex(6)}_{safe_name}"
            path.write_bytes(raw)
            written.append(path)
            created.append(CandidateDocument(
                candidate_id=candidate_id, original_filename=filename, stored_path=str(path),
                content_type=file.content_type or "application/octet-stream", size_bytes=len(raw),
            ))
        db.add_all(created)
        db.commit()
    except Exception:
        db.rollback()
        for path in written:
            if path.is_file():
                path.unlink()
        raise
    return candidate_json(candidate)


@router.get("/candidate-documents/{document_id}", dependencies=[Depends(require_recruiter)])
def download_candidate_document(document_id: int, db: Session = Depends(get_db)):
    document = db.get(CandidateDocument, document_id)
    if not document or not DEMO_MODE and document.candidate.is_demo:
        raise HTTPException(404, "Document not found")
    path = Path(document.stored_path).resolve()
    root = UPLOAD_DIR.resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise HTTPException(404, "Document file is missing.")
    return FileResponse(path, filename=document.original_filename, media_type=document.content_type)


@router.delete("/candidate-documents/{document_id}", dependencies=[Depends(require_recruiter)])
def delete_candidate_document(document_id: int, db: Session = Depends(get_db)):
    document = db.get(CandidateDocument, document_id)
    if not document or not DEMO_MODE and document.candidate.is_demo:
        raise HTTPException(404, "Document not found")
    path = Path(document.stored_path)
    db.delete(document)
    db.commit()
    if path.is_file():
        path.unlink()
    return {"deleted": True}
