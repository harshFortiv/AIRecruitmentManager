import json

from conftest import client, create_job, docx_bytes


def test_workflow_a_resume_candidate_job_application_and_duplicate_prevention(headers, monkeypatch):
    from backend.app.routes import candidates as candidate_routes

    monkeypatch.setattr(
        candidate_routes,
        "upload_resume_to_storage",
        lambda **kwargs: f"{kwargs['candidate_id']}/{kwargs['original_filename']}",
    )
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
    assert candidate["resume_path"].endswith("/taylor.docx")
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
