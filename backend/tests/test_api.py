import io
import json
import os
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

test_id = uuid.uuid4().hex
test_db = Path(tempfile.gettempdir(), f"fortiv_ats_{test_id}.db").as_posix()
os.environ["DATABASE_URL"] = f"sqlite:///{test_db}"
os.environ["JWT_SECRET"] = "test-only-signing-secret-that-is-long-enough"
os.environ["UPLOAD_DIR"] = Path(tempfile.gettempdir(), f"fortiv_uploads_{test_id}").as_posix()
os.environ["DEMO_SEED"] = "false"

from backend.app import main  # noqa: E402
from backend.app.ai import gemini_client  # noqa: E402
from backend.app.routes import emails, questions  # noqa: E402

app = main.app
client = TestClient(app)


@pytest.fixture(scope="module")
def headers():
    status = client.get("/api/auth/setup-status")
    assert status.status_code == 200
    if status.json()["setup_required"]:
        response = client.post(
            "/api/auth/setup",
            json={"name": "Test Recruiter", "email": "recruiter@example.com", "password": "secure-test-password"},
        )
    else:
        response = client.post(
            "/api/auth/login",
            json={"email": "recruiter@example.com", "password": "secure-test-password"},
        )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def docx_bytes(text: str) -> bytes:
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def create_candidate(headers, name=None):
    name = name or f"Candidate {uuid.uuid4().hex[:8]}"
    response = client.post(
        "/api/candidates",
        headers=headers,
        json={"name": name, "email": f"{uuid.uuid4().hex}@example.com", "skills": ["Python"]},
    )
    assert response.status_code == 200, response.text
    return response.json()


def create_job(headers, **overrides):
    payload = {
        "title": f"Backend Engineer {uuid.uuid4().hex[:6]}",
        "department": "Engineering",
        "location": "Remote",
        "description": "Build APIs with Python and FastAPI.",
        "skills": ["Python", "FastAPI", "SQL"],
        "qualifications": "Relevant backend experience",
        "experience_min": 3,
    }
    payload.update(overrides)
    response = client.post("/api/jobs", headers=headers, json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_protected_api_requires_login():
    assert client.get("/api/candidates").status_code == 401


def test_first_user_setup_and_setup_lockout(headers):
    assert client.get("/api/auth/setup-status").json() == {"setup_required": False}
    denied = client.post(
        "/api/auth/setup",
        json={"name": "Other Admin", "email": "other@example.com", "password": "another-secure-password"},
    )
    assert denied.status_code == 409
    assert client.get("/api/candidates", headers=headers).status_code == 200
    assert client.get("/api/candidates", headers=headers).json() == []
    assert client.get("/api/jobs", headers=headers).json() == []
    assert client.get("/api/questions", headers=headers).json() == []
    assert client.get("/api/email-templates", headers=headers).json() == []
    user = client.get("/api/auth/me", headers=headers)
    assert user.status_code == 200
    assert user.json()["email"] == "recruiter@example.com"


def test_existing_demo_records_are_hidden_but_preserved(headers):
    demo_candidate = main.Candidate(name="Hidden Sample Candidate", email="hidden-sample@example.com", is_demo=True)
    demo_job = main.Job(title="Hidden Sample Role", is_demo=True)
    with main.SessionLocal() as db:
        db.add_all([demo_candidate, demo_job])
        db.commit()
        db.refresh(demo_candidate)
        db.refresh(demo_job)
        candidate_id, job_id = demo_candidate.id, demo_job.id
    assert client.get("/api/candidates", headers=headers).json() == []
    assert client.get("/api/jobs", headers=headers).json() == []
    assert client.get(f"/api/candidates/{candidate_id}", headers=headers).status_code == 404
    with main.SessionLocal() as db:
        assert db.get(main.Candidate, candidate_id) is not None
        assert db.get(main.Job, job_id) is not None
    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["total_candidates"] == 0
    assert dashboard["active_jobs"] == 0


def test_ask_ai_search_and_summary_use_local_database_records(headers, monkeypatch):
    candidate = create_candidate(headers, "Avery Database")
    client.patch(
        f"/api/candidates/{candidate['id']}",
        headers=headers,
        json={"skills": ["Python", "FastAPI"], "experience": 6, "title": "API Engineer"},
    )
    monkeypatch.setenv("GEMINI_API_KEY", "configured-but-not-used-for-private-candidate-data")
    search = client.post(
        "/api/ai/ask",
        headers=headers,
        json={"prompt": "Find candidates with Python and FastAPI experience"},
    )
    assert search.status_code == 200
    assert search.json()["provider"] == "database"
    assert "Avery Database" in search.json()["answer"]
    summary = client.post(
        "/api/ai/ask",
        headers=headers,
        json={"prompt": "Summarize Avery Database"},
    )
    assert summary.status_code == 200
    assert summary.json()["provider"] == "database"
    assert "6 years of experience" in summary.json()["answer"]


def test_workflow_a_resume_candidate_job_application_and_duplicate_prevention(headers):
    job = create_job(headers, title="Backend Platform Engineer")
    resume = docx_bytes(
        "Taylor Test\n"
        "taylor.test@example.com\n"
        "Backend Engineer with 5 years of experience\n"
        "Skills: Python, FastAPI\n"
        "Education:\nBSc Computer Science\n"
        "Work Experience:\nBuilt APIs and services."
    )
    candidate_response = client.post(
        "/api/candidates/from-resume",
        headers=headers,
        data={
            "candidate": json.dumps({
                "name": "Taylor Test",
                "email": "",
                "phone": "",
                "location": "Seattle",
                "title": "Backend Engineer",
                "experience": 0,
                "skills": [],
                "education": "",
                "experience_summary": "",
            })
        },
        files={"file": ("taylor.docx", resume, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert candidate_response.status_code == 200, candidate_response.text
    candidate = candidate_response.json()
    assert candidate["email"] == "taylor.test@example.com"
    assert candidate["experience"] == 5
    assert {"Python", "FastAPI"}.issubset(candidate["skills"])
    assert candidate["education"]

    created = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"], "status": "Review", "notes": "Resume reviewed."},
    )
    assert created.status_code == 200, created.text
    application = created.json()
    assert application["notes"] == "Resume reviewed."
    assert application["status_history"][0]["status"] == "Review"
    duplicate = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"]},
    )
    assert duplicate.status_code == 409
    detail = client.get(f"/api/applications/{application['id']}", headers=headers)
    assert detail.json()["candidate"]["name"] == "Taylor Test"


def test_workflow_b_real_ai_screening_saves_only_valid_results(headers, monkeypatch):
    job = create_job(headers, title="Senior API Engineer")
    resume = docx_bytes("Jordan Example\njordan@example.com\nPython FastAPI SQL engineer with 6 years of experience.")
    prompts = []

    def fake_gemini(prompt):
        prompts.append(prompt)
        return {
            "score": 91,
            "matched_skills": ["Python", "FastAPI"],
            "missing_skills": ["SQL"],
            "experience_summary": "Six years building APIs is stated in the resume.",
            "recommendation": "Strong match",
            "explanation": "The resume states Python and FastAPI experience; SQL is not identified.",
        }

    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-used-by-mock")
    monkeypatch.setattr(gemini_client, "gemini_json", fake_gemini)
    response = client.post(
        f"/api/jobs/{job['id']}/screen-resumes",
        headers=headers,
        data={"consent_to_gemini": "true"},
        files=[("files", ("jordan.docx", resume, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )
    assert response.status_code == 200, response.text
    application = response.json()[0]
    screening = application["latest_screening"]
    assert screening["score"] == 91
    assert screening["matched_skills"] == ["Python", "FastAPI"]
    assert "Jordan Example" in prompts[0] and "Senior API Engineer" in prompts[0]
    saved = client.get("/api/screenings", headers=headers).json()
    assert any(result["candidate"] == "Jordan Example" and result["score"] == 91 for result in saved)

    missing_consent = client.post(
        f"/api/jobs/{job['id']}/screen-resumes",
        headers=headers,
        data={"consent_to_gemini": "false"},
        files=[("files", ("jordan.docx", resume, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )
    assert missing_consent.status_code == 400


def test_screening_failure_has_no_success_shaped_result(headers, monkeypatch):
    job = create_job(headers)
    before = len(client.get("/api/candidates", headers=headers).json())
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    response = client.post(
        f"/api/jobs/{job['id']}/screen-resumes",
        headers=headers,
        data={"consent_to_gemini": "true"},
        files=[("files", ("resume.docx", docx_bytes("A Person\nPython developer"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )
    assert response.status_code == 503
    assert len(client.get("/api/candidates", headers=headers).json()) == before


def test_workflow_c_generated_questions_require_recruiter_confirmation(headers, monkeypatch):
    job = create_job(headers, title="Data Platform Engineer")
    before = len(client.get("/api/questions", headers=headers).json())
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-used-by-mock")
    monkeypatch.setattr(
        questions,
        "gemini_json",
        lambda prompt: {
            "questions": [
                {"text": "How would you design a reliable ingestion service?", "expected_answer": "Discuss retries and validation.", "evaluation_criteria": "Reliability and tradeoffs."},
                {"text": "How do you diagnose a slow query?", "expected_answer": "Use query plans.", "evaluation_criteria": "Methodical investigation."},
            ]
        },
    )
    generated = client.post(
        f"/api/jobs/{job['id']}/generate-questions",
        headers=headers,
        json={"category": "Technical", "difficulty": "Medium", "count": 2},
    )
    assert generated.status_code == 200, generated.text
    assert len(generated.json()["questions"]) == 2
    assert len(client.get("/api/questions", headers=headers).json()) == before
    saved = client.post(
        "/api/questions/batch",
        headers=headers,
        json={"questions": [
            {**question, "role": job["title"], "category": "Technical", "difficulty": "Medium"}
            for question in generated.json()["questions"]
        ]},
    )
    assert saved.status_code == 200, saved.text
    assert len(client.get("/api/questions", headers=headers).json()) == before + 2


def test_workflow_d_interview_feedback_and_status_persist(headers):
    candidate = create_candidate(headers)
    job = create_job(headers)
    application = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"]},
    ).json()
    interview = client.post(
        "/api/interviews",
        headers=headers,
        json={
            "application_id": application["id"],
            "interviewer": "Morgan Recruiter",
            "scheduled_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            "notes": "Prepare system design discussion.",
        },
    )
    assert interview.status_code == 200, interview.text
    interview_id = interview.json()["id"]
    feedback = client.post(
        f"/api/interviews/{interview_id}/feedback",
        headers=headers,
        json={"rating": 5, "comments": "Clear problem solving.", "recommendation": "Strong yes"},
    )
    assert feedback.status_code == 200
    updated = client.patch(
        f"/api/interviews/{interview_id}",
        headers=headers,
        json={"status": "Completed", "notes": "Strong technical discussion."},
    )
    assert updated.status_code == 200
    persisted = next(item for item in client.get("/api/interviews", headers=headers).json() if item["id"] == interview_id)
    assert persisted["status"] == "Completed"
    assert persisted["notes"] == "Strong technical discussion."
    assert persisted["feedback"][0]["rating"] == 5


def test_workflow_e_dashboard_uses_live_database_records(headers):
    before = client.get("/api/dashboard", headers=headers).json()
    candidate = create_candidate(headers)
    job = create_job(headers)
    application = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"], "status": "Shortlisted"},
    )
    assert application.status_code == 200
    after = client.get("/api/dashboard", headers=headers).json()
    assert after["total_candidates"] == before["total_candidates"] + 1
    assert after["active_jobs"] == before["active_jobs"] + 1
    assert after["applications"] == before["applications"] + 1
    assert after["shortlisted"] == before["shortlisted"] + 1
    assert next(item["value"] for item in after["pipeline"] if item["name"] == "Shortlisted") == next(
        item["value"] for item in before["pipeline"] if item["name"] == "Shortlisted"
    ) + 1


def test_candidate_resume_upload_validation_and_email_draft_persistence(headers):
    candidate = create_candidate(headers)
    bad_resume = client.post(
        f"/api/candidates/{candidate['id']}/resume",
        headers=headers,
        files={"file": ("resume.txt", b"not a resume", "text/plain")},
    )
    assert bad_resume.status_code == 415
    draft = client.post(
        "/api/email-drafts",
        headers=headers,
        json={"recipient": "first@example.com, second@example.com", "subject": "Interview", "body": "Hello"},
    )
    assert draft.status_code == 200
    assert draft.json()["recipient"] == "first@example.com, second@example.com"
    updated = client.patch(
        f"/api/email-drafts/{draft.json()['id']}",
        headers=headers,
        json={"recipient": "first@example.com", "subject": "Updated", "body": "Updated draft"},
    )
    assert updated.status_code == 200
    assert updated.json()["subject"] == "Updated"
    not_sent = client.post(f"/api/email-drafts/{draft.json()['id']}/send", headers=headers)
    assert not_sent.status_code == 501
    assert "no email was sent" in not_sent.json()["detail"]


def test_email_ai_generation_is_a_draft_and_does_not_send_or_save(headers, monkeypatch):
    job = create_job(headers, title="Email Context Engineer")
    prompts = []
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-used-by-mock")
    monkeypatch.setattr(
        emails,
        "gemini_json",
        lambda prompt: prompts.append(prompt) or {
            "subject": "Interview for {{job_title}}",
            "body": "Hello {{candidate_name}}, let's discuss {{job_title}}.",
        },
    )
    before = len(client.get("/api/email-drafts", headers=headers).json())
    generated = client.post(
        "/api/email-drafts/generate",
        headers=headers,
        json={"purpose": "Invite a candidate to an initial interview", "job_id": job["id"]},
    )
    assert generated.status_code == 200
    assert generated.json()["subject"] == "Interview for {{job_title}}"
    assert job["description"] in prompts[0]
    assert len(client.get("/api/email-drafts", headers=headers).json()) == before
