import json

from backend.app.ai.matching import assess_candidate
from backend.app.database.connection import SessionLocal
from backend.app.models.entities import Candidate, Job, ScreeningResult
from conftest import client, create_candidate, create_job


def test_skill_and_experience_scores_are_weighted_transparently():
    candidate = Candidate(
        name="Evidence Candidate",
        title="",
        experience=2,
        skills=json.dumps(["Python"]),
        education="",
        experience_summary="",
        resume_text="",
    )
    job = Job(
        title="Backend Engineer",
        description="",
        skills=json.dumps(["Python"]),
        qualifications="",
        experience_min=4,
    )

    assessment = assess_candidate(
        candidate,
        job,
        weights={"skills": 0.5, "experience": 0.25, "education": 0.1, "description": 0},
    )

    assert assessment.score == 83
    assert assessment.matched_skills == ["Python"]
    assert assessment.missing_skills == []
    assert assessment.score_breakdown["component_scores"]["skills"] == 100
    assert assessment.score_breakdown["component_scores"]["experience"] == 50
    assert assessment.score_breakdown["effective_weights"]["skills"] == 2 / 3
    assert assessment.score_breakdown["effective_weights"]["experience"] == 1 / 3


def test_education_relevance_uses_only_recorded_information():
    candidate = Candidate(
        name="Education Candidate",
        title="",
        experience=0,
        skills="[]",
        education="BSc Computer Science",
        experience_summary="",
        resume_text="",
    )
    job = Job(
        title="Software Engineer",
        description="",
        skills="[]",
        qualifications="Bachelor's degree in Computer Science",
        experience_min=0,
    )

    assessment = assess_candidate(candidate, job)

    assert assessment.score_breakdown["component_scores"]["education"] == 100
    assert assessment.education_summary == "BSc Computer Science"


def test_missing_resume_information_is_not_invented_or_scored_as_negative():
    candidate = Candidate(
        name="Unscreened Candidate",
        title="",
        experience=0,
        skills="[]",
        education="",
        experience_summary="",
        resume_text="",
    )
    job = Job(
        title="Backend Engineer",
        description="Build Python services",
        skills=json.dumps(["Python"]),
        qualifications="Bachelor degree in Computer Science",
        experience_min=4,
    )

    assessment = assess_candidate(candidate, job)

    assert assessment.score == 0
    assert assessment.matched_skills == []
    assert assessment.missing_skills == ["Python"]
    assert assessment.score_breakdown["component_scores"]["skills"] is None
    assert assessment.score_breakdown["component_scores"]["experience"] is None
    assert assessment.score_breakdown["component_scores"]["education"] is None
    assert assessment.recommendation == "Insufficient information"
    assert "not that the candidate is unqualified" in assessment.explanation
    assert "No resume text or profile details" in assessment.resume_summary


def test_protected_characteristics_do_not_affect_description_score():
    job = Job(
        title="Software Developer",
        description="Seeking a software developer, age 29, male, married, Christian.",
        skills="[]",
        qualifications="",
        experience_min=0,
    )
    candidate_without_personal_details = Candidate(
        name="Candidate A",
        title="",
        experience=0,
        skills="[]",
        education="",
        experience_summary="",
        resume_text="Software developer.",
    )
    candidate_with_personal_details = Candidate(
        name="Candidate B",
        title="",
        experience=0,
        skills="[]",
        education="",
        experience_summary="",
        resume_text="Software developer. Age 29, male, married, Christian.",
    )

    without_details = assess_candidate(candidate_without_personal_details, job)
    with_details = assess_candidate(candidate_with_personal_details, job)

    assert (
        without_details.score_breakdown["component_scores"]["description"]
        == with_details.score_breakdown["component_scores"]["description"]
    )


def test_job_matching_persists_and_reuses_unchanged_results(headers):
    job = create_job(
        headers,
        title="Candidate matching role",
        description="Build APIs using Python, FastAPI, and SQL.",
        skills=["Python", "FastAPI", "SQL"],
        experience_min=4,
        qualifications="Bachelor degree in Computer Science",
    )
    candidate = create_candidate(headers, name="Matching Candidate")
    updated_candidate = client.patch(
        f"/api/candidates/{candidate['id']}",
        headers=headers,
        json={
            "experience": 2,
            "skills": ["Python"],
            "education": "BSc Computer Science",
            "experience_summary": "Built Python APIs for four years.",
        },
    )
    assert updated_candidate.status_code == 200
    application = client.post(
        "/api/applications",
        headers=headers,
        json={"candidate_id": candidate["id"], "job_id": job["id"]},
    )
    assert application.status_code == 200
    application_id = application.json()["id"]

    with SessionLocal() as db:
        candidate_record = db.get(Candidate, candidate["id"])
        candidate_record.resume_text = (
            "Python and FastAPI engineer. Built SQL APIs for 4 years. "
            "Education: BSc Computer Science."
        )
        db.commit()

    first = client.post(f"/api/jobs/{job['id']}/match-candidates", headers=headers)
    assert first.status_code == 200, first.text
    result = first.json()[0]
    assert result["application_id"] == application_id
    assert result["candidate_id"] == candidate["id"]
    assert result["job_id"] == job["id"]
    assert result["matched_skills"] == ["Python", "FastAPI", "SQL"]
    assert result["missing_skills"] == []
    assert result["education_summary"] == "BSc Computer Science"
    assert result["resume_summary"].startswith("Python and FastAPI engineer.")
    assert result["created_at"]
    assert result["application_status"] == "New"
    assert result["score_breakdown"]["configured_weights"]["skills"] == 0.5

    repeated = client.post(f"/api/jobs/{job['id']}/match-candidates", headers=headers)
    assert repeated.status_code == 200
    assert repeated.json()[0]["id"] == result["id"]
    with SessionLocal() as db:
        assert db.query(ScreeningResult).filter_by(application_id=application_id).count() == 1

    saved = client.get(f"/api/jobs/{job['id']}/matches", headers=headers)
    assert saved.status_code == 200
    assert saved.json()[0]["id"] == result["id"]
    single_match = client.post(
        f"/api/jobs/{job['id']}/candidates/{candidate['id']}/match",
        headers=headers,
    )
    assert single_match.status_code == 200
    assert single_match.json()["id"] == result["id"]

    manual_decision = client.patch(
        f"/api/applications/{application_id}",
        headers=headers,
        json={"status": "Shortlisted"},
    )
    assert manual_decision.status_code == 200
    assert client.get(f"/api/jobs/{job['id']}/matches", headers=headers).json()[0]["application_status"] == "Shortlisted"

    changed_job = client.patch(
        f"/api/jobs/{job['id']}",
        headers=headers,
        json={"description": "Build Python, FastAPI, SQL, and Kubernetes services."},
    )
    assert changed_job.status_code == 200
    refreshed = client.post(f"/api/jobs/{job['id']}/match-candidates", headers=headers)
    assert refreshed.status_code == 200
    assert refreshed.json()[0]["id"] != result["id"]


def test_matching_requires_authentication_and_valid_job_candidate_ids(headers):
    unauthenticated = client.post("/api/jobs/1/match-candidates")
    assert unauthenticated.status_code == 401

    invalid_job = client.post("/api/jobs/999999/match-candidates", headers=headers)
    assert invalid_job.status_code == 404

    job = create_job(headers, title="Candidate ID validation")
    invalid_candidate = client.post(
        f"/api/jobs/{job['id']}/candidates/999999/match",
        headers=headers,
    )
    assert invalid_candidate.status_code == 404
