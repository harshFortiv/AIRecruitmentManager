from backend.app.database.connection import SessionLocal
from backend.app.models.entities import Candidate as CandidateModel
from conftest import client, create_candidate, create_job


def test_hired_stage_is_persisted_and_counted_in_dashboard(headers):
    candidate = create_candidate(headers, name="Hired stage candidate")
    job = create_job(headers, title="Hired stage role")
    created = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"]},
    )
    assert created.status_code == 200, created.text

    updated = client.patch(
        f"/api/applications/{created.json()['id']}",
        headers=headers,
        json={"status": "Hired"},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "Hired"
    assert [event["status"] for event in updated.json()["status_history"]] == ["New", "Hired"]

    dashboard = client.get("/api/dashboard", headers=headers)
    assert dashboard.status_code == 200
    assert next(item["value"] for item in dashboard.json()["pipeline"] if item["name"] == "Hired") == 1


def test_candidate_resume_uses_authenticated_short_lived_storage_link(headers, monkeypatch):
    from backend.app.routes import candidates as candidate_routes

    candidate = create_candidate(headers, name="Resume link candidate")
    path = f"{candidate['id']}/stored-resume.pdf"
    with SessionLocal() as db:
        db_candidate = db.get(CandidateModel, candidate["id"])
        db_candidate.resume_path = path
        db.commit()

    observed = {}

    def create_signed_url(object_path, expires_in):
        observed["path"] = object_path
        observed["expires_in"] = expires_in
        return "https://storage.example/signed-resume"

    monkeypatch.setattr(candidate_routes, "create_resume_signed_url", create_signed_url)

    response = client.get(f"/api/candidates/{candidate['id']}/resume", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"url": "https://storage.example/signed-resume", "expires_in": 300}
    assert observed == {"path": path, "expires_in": 300}
    assert client.get(f"/api/candidates/{candidate['id']}/resume").status_code == 401
