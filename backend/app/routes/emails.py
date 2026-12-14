import re
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..core.authorization import require_recruiter
from ..ai.gemini_client import gemini_json
from ..ai.prompts import email_draft_prompt
from ..core.dependencies import current_user
from ..database.connection import get_db
from ..models.entities import EmailDraft, EmailTemplate, Job
from ..schemas.contracts import EmailDraftGenerationInput, EmailDraftInput, EmailTemplateInput
from ..utils.helpers import parse_text, serialize, visible_record, visible_records
router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
@router.get("/email-templates")
def list_email_templates(db: Session = Depends(get_db)):
    return [serialize(t, ["id", "name", "subject", "body", "category"]) for t in visible_records(db, EmailTemplate).order_by(EmailTemplate.id.desc()).all()]


@router.post("/email-templates", dependencies=[Depends(require_recruiter)])
def create_email_template(payload: EmailTemplateInput, db: Session = Depends(get_db)):
    template = EmailTemplate(**payload.model_dump())
    db.add(template)
    db.commit()
    db.refresh(template)
    return serialize(template, ["id", "name", "subject", "body", "category"])


@router.patch("/email-templates/{template_id}", dependencies=[Depends(require_recruiter)])
def update_email_template(template_id: int, payload: EmailTemplateInput, db: Session = Depends(get_db)):
    template = visible_record(db, EmailTemplate, template_id)
    if not template:
        raise HTTPException(404, "Email template not found")
    for key, value in payload.model_dump().items():
        setattr(template, key, value)
    db.commit()
    db.refresh(template)
    return serialize(template, ["id", "name", "subject", "body", "category"])


@router.delete("/email-templates/{template_id}", dependencies=[Depends(require_recruiter)])
def delete_email_template(template_id: int, db: Session = Depends(get_db)):
    template = visible_record(db, EmailTemplate, template_id)
    if not template:
        raise HTTPException(404, "Email template not found")
    db.query(EmailDraft).filter(EmailDraft.template_id == template_id).update(
        {EmailDraft.template_id: None},
        synchronize_session=False,
    )
    db.delete(template)
    db.commit()
    return {"deleted": True}


@router.get("/email-provider")
def email_provider_status():
    return {"configured": False, "provider": None, "message": "External email sending is not configured. Drafts can be saved here and sent from your email client."}


@router.post("/email-drafts/generate", dependencies=[Depends(require_recruiter)])
def generate_email_draft(payload: EmailDraftGenerationInput, db: Session = Depends(get_db)):
    job = visible_record(db, Job, payload.job_id) if payload.job_id else None
    if payload.job_id and not job:
        raise HTTPException(404, "Job not found")
    context = {
        "purpose": payload.purpose,
        "job": {
            "title": job.title,
            "description": job.description,
            "required_skills": parse_text(job.skills),
        } if job else None,
    }
    try:
        result = gemini_json(email_draft_prompt(context))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, "AI email drafting failed.") from exc
    if not isinstance(result.get("subject"), str) or not isinstance(result.get("body"), str):
        raise HTTPException(502, "AI email drafting returned an invalid response.")
    return {"subject": result["subject"], "body": result["body"]}


@router.get("/email-drafts")
def list_email_drafts(db: Session = Depends(get_db)):
    drafts = db.query(EmailDraft).order_by(EmailDraft.updated_at.desc()).all()
    return [serialize(draft, ["id", "recipient", "subject", "body", "status", "template_id", "created_at", "updated_at"]) for draft in drafts]


@router.post("/email-drafts", dependencies=[Depends(require_recruiter)])
def create_email_draft(payload: EmailDraftInput, db: Session = Depends(get_db)):
    recipients = [address.strip() for address in payload.recipient.split(",") if address.strip()]
    if not recipients or any(not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", address) for address in recipients):
        raise HTTPException(422, "Enter one or more valid recipient email addresses separated by commas.")
    if payload.template_id and not visible_record(db, EmailTemplate, payload.template_id):
        raise HTTPException(404, "Email template not found")
    draft = EmailDraft(**{**payload.model_dump(), "recipient": ", ".join(recipients)})
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return serialize(draft, ["id", "recipient", "subject", "body", "status", "template_id", "created_at", "updated_at"])


@router.patch("/email-drafts/{draft_id}", dependencies=[Depends(require_recruiter)])
def update_email_draft(draft_id: int, payload: EmailDraftInput, db: Session = Depends(get_db)):
    draft = db.get(EmailDraft, draft_id)
    if not draft:
        raise HTTPException(404, "Email draft not found")
    recipients = [address.strip() for address in payload.recipient.split(",") if address.strip()]
    if not recipients or any(not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", address) for address in recipients):
        raise HTTPException(422, "Enter one or more valid recipient email addresses separated by commas.")
    for key, value in payload.model_dump().items():
        setattr(draft, key, ", ".join(recipients) if key == "recipient" else value)
    db.commit()
    db.refresh(draft)
    return serialize(draft, ["id", "recipient", "subject", "body", "status", "template_id", "created_at", "updated_at"])


@router.delete("/email-drafts/{draft_id}", dependencies=[Depends(require_recruiter)])
def delete_email_draft(draft_id: int, db: Session = Depends(get_db)):
    draft = db.get(EmailDraft, draft_id)
    if not draft:
        raise HTTPException(404, "Email draft not found")
    db.delete(draft)
    db.commit()
    return {"deleted": True}


@router.post("/email-drafts/{draft_id}/send", dependencies=[Depends(require_recruiter)])
def send_email_draft(draft_id: int, db: Session = Depends(get_db)):
    if not db.get(EmailDraft, draft_id):
        raise HTTPException(404, "Email draft not found")
    raise HTTPException(501, "External email delivery is not configured; no email was sent.")
