from datetime import datetime, timedelta, timezone

from conftest import client, create_candidate, create_job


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
