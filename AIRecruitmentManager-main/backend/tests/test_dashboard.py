from conftest import client, create_candidate, create_job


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
