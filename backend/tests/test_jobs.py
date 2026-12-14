from uuid import uuid4

from conftest import client, create_candidate


def test_job_crud_deactivation_and_application_relationship(headers):
    payload = {
        "title": "Principal API Engineer",
        "department": "Platform",
        "description": "Own and evolve production API services.",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "experience_min": 6.5,
        "qualifications": "Relevant backend experience",
        "type": "Full-time",
        "location": "Remote",
        "vacancies": 3,
        "status": "Open",
    }
    created = client.post("/api/jobs", headers=headers, json=payload)
    assert created.status_code == 200, created.text
    job = created.json()
    assert job["title"] == payload["title"]
    assert job["vacancies"] == 3
    assert job["status"] == "Open"
    assert job["created_at"]
    assert job["skills"] == payload["skills"]

    listed = client.get("/api/jobs?search=Platform", headers=headers)
    assert listed.status_code == 200
    assert any(item["id"] == job["id"] for item in listed.json())

    candidate = create_candidate(headers, name=f"Job applicant {uuid4().hex[:8]}")
    application = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"]},
    )
    assert application.status_code == 200, application.text

    details = client.get(f"/api/jobs/{job['id']}", headers=headers)
    assert details.status_code == 200
    assert details.json()["applicants"][0]["candidate"]["id"] == candidate["id"]

    updated = client.patch(
        f"/api/jobs/{job['id']}",
        headers=headers,
        json={"title": "Principal Platform Engineer", "vacancies": 5, "status": "Closed"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == "Principal Platform Engineer"
    assert updated.json()["vacancies"] == 5
    assert updated.json()["status"] == "Closed"

    listed_after_deactivation = client.get("/api/jobs", headers=headers)
    closed_job = next(item for item in listed_after_deactivation.json() if item["id"] == job["id"])
    assert closed_job["status"] == "Closed"

    deleted = client.delete(f"/api/jobs/{job['id']}", headers=headers)
    assert deleted.status_code == 200
    assert client.get(f"/api/jobs/{job['id']}", headers=headers).status_code == 404
    assert client.get(f"/api/candidates/{candidate['id']}", headers=headers).status_code == 200


def test_job_endpoints_require_authentication():
    assert client.get("/api/jobs").status_code == 401
    assert client.post("/api/jobs", json={"title": "Protected role"}).status_code == 401


def test_job_input_validation_returns_field_errors(headers):
    invalid_payloads = (
        {"title": "   "},
        {"title": "Engineer", "vacancies": 0},
        {"title": "Engineer", "vacancies": 1.5},
        {"title": "Engineer", "experience_min": -1},
        {"title": "Engineer", "status": "Active"},
        {"title": "Engineer", "type": "Temporary"},
    )
    for payload in invalid_payloads:
        response = client.post("/api/jobs", headers=headers, json=payload)
        assert response.status_code == 422, (payload, response.text)
        assert response.json()["detail"]


def test_unknown_job_returns_404(headers):
    assert client.get("/api/jobs/999999", headers=headers).status_code == 404
    assert client.patch(
        "/api/jobs/999999",
        headers=headers,
        json={"status": "Closed"},
    ).status_code == 404
    assert client.delete("/api/jobs/999999", headers=headers).status_code == 404
