from backend.app import main
from conftest import client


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
