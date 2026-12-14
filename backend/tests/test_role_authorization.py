from uuid import uuid4

from conftest import client, create_candidate, create_job
from backend.app.database.connection import SessionLocal
from backend.app.models.entities import Candidate as CandidateRecord


def _create_role_user(admin_headers, role: str):
    email = f"{uuid4().hex}@example.com"
    created = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "name": f"{role} Test User",
            "email": email,
            "password": "secure-role-test-password",
            "role": role,
        },
    )
    assert created.status_code == 201, created.text
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": "secure-role-test-password"},
    )
    assert login.status_code == 200, login.text
    return created.json(), {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_admin_manages_users_and_cannot_demote_last_admin(headers):
    listed = client.get("/api/users", headers=headers)
    assert listed.status_code == 200
    assert all("password_hash" not in user for user in listed.json())

    viewer, _ = _create_role_user(headers, "Viewer")
    changed = client.patch(
        f"/api/users/{viewer['id']}/role",
        headers=headers,
        json={"role": "Recruiter"},
    )
    assert changed.status_code == 200
    assert changed.json()["role"] == "recruiter"

    admin = client.get("/api/auth/me", headers=headers).json()
    demote_last_admin = client.patch(
        f"/api/users/{admin['id']}/role",
        headers=headers,
        json={"role": "Viewer"},
    )
    assert demote_last_admin.status_code == 409


def test_recruiter_can_manage_recruitment_but_not_users(headers):
    _, recruiter_headers = _create_role_user(headers, "Recruiter")

    candidate = client.post(
        "/api/candidates",
        headers=recruiter_headers,
        json={"name": "Recruiter-created candidate"},
    )
    assert candidate.status_code == 200

    job = client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={"title": "Recruiter-created role"},
    )
    assert job.status_code == 200

    assert client.get("/api/candidates", headers=recruiter_headers).status_code == 200
    assert client.get("/api/users", headers=recruiter_headers).status_code == 403
    assert client.post(
        "/api/users",
        headers=recruiter_headers,
        json={
            "name": "Forbidden User",
            "email": f"{uuid4().hex}@example.com",
            "password": "secure-role-test-password",
            "role": "Viewer",
        },
    ).status_code == 403


def test_viewer_is_read_only_and_cannot_view_resume_files(headers):
    candidate = create_candidate(headers)
    with SessionLocal() as db:
        record = db.get(CandidateRecord, candidate["id"])
        record.resume_text = "Private resume text for access-control testing."
        record.resume_path = f"{candidate['id']}/private-test-resume.docx"
        db.commit()
    job = create_job(headers)
    application = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"]},
    ).json()
    _, viewer_headers = _create_role_user(headers, "Viewer")

    for path in ("/api/dashboard", "/api/candidates", "/api/jobs", "/api/applications", "/api/questions", "/api/screenings"):
        assert client.get(path, headers=viewer_headers).status_code == 200

    viewer_profile = client.get(
        f"/api/candidates/{candidate['id']}",
        headers=viewer_headers,
    )
    assert viewer_profile.status_code == 200
    assert viewer_profile.json()["resume_text"] == ""
    assert viewer_profile.json()["resume_path"] is None

    assert client.get(
        f"/api/candidates/{candidate['id']}/resume",
        headers=viewer_headers,
    ).status_code == 403
    assert client.get("/api/candidate-documents/1", headers=viewer_headers).status_code == 403
    assert client.get("/api/users", headers=viewer_headers).status_code == 403

    writes = (
        client.post("/api/candidates", headers=viewer_headers, json={"name": "No write"}),
        client.patch(f"/api/candidates/{candidate['id']}", headers=viewer_headers, json={"title": "No write"}),
        client.post("/api/jobs", headers=viewer_headers, json={"title": "No write"}),
        client.patch(f"/api/jobs/{job['id']}", headers=viewer_headers, json={"status": "Closed"}),
        client.post(
            "/api/applications",
            headers=viewer_headers,
            json={"candidate_id": candidate["id"], "job_id": job["id"]},
        ),
        client.patch(
            f"/api/applications/{application['id']}",
            headers=viewer_headers,
            json={"status": "Rejected"},
        ),
        client.post(
            f"/api/applications/{application['id']}/screen",
            headers=viewer_headers,
            json={"consent_to_gemini": False},
        ),
        client.post("/api/questions", headers=viewer_headers, json={"text": "No write"}),
        client.post("/api/ai/ask", headers=viewer_headers, json={"prompt": "No write"}),
        client.post(
            "/api/email-drafts",
            headers=viewer_headers,
            json={"recipient": "candidate@example.com", "subject": "No write", "body": "No write"},
        ),
        client.post(
            "/api/interviews",
            headers=viewer_headers,
            json={
                "application_id": application["id"],
                "interviewer": "No write",
                "scheduled_at": "2027-01-01T10:00:00Z",
            },
        ),
    )
    assert all(response.status_code == 403 for response in writes)


def test_role_change_applies_to_existing_token(headers):
    recruiter, recruiter_headers = _create_role_user(headers, "Recruiter")

    assert client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={"title": "Role before update"},
    ).status_code == 200

    changed = client.patch(
        f"/api/users/{recruiter['id']}/role",
        headers=headers,
        json={"role": "Viewer"},
    )
    assert changed.status_code == 200

    assert client.get("/api/jobs", headers=recruiter_headers).status_code == 200
    assert client.post(
        "/api/jobs",
        headers=recruiter_headers,
        json={"title": "Role after update"},
    ).status_code == 403
