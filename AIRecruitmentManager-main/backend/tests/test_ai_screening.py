from backend.app.ai import gemini_client
from conftest import client, create_job, docx_bytes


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


def test_ai_screening_cannot_return_a_rejection_recommendation(headers, monkeypatch):
    job = create_job(headers)
    before = len(client.get("/api/candidates", headers=headers).json())
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-used-by-mock")
    monkeypatch.setattr(
        gemini_client,
        "gemini_json",
        lambda _prompt: {
            "score": 12,
            "matched_skills": [],
            "missing_skills": ["Python", "FastAPI", "SQL"],
            "experience_summary": "No experience was stated.",
            "recommendation": "Reject this candidate.",
            "explanation": "No listed skills were evidenced.",
        },
    )

    response = client.post(
        f"/api/jobs/{job['id']}/screen-resumes",
        headers=headers,
        data={"consent_to_gemini": "true"},
        files=[("files", ("candidate.docx", docx_bytes("Candidate\nResume content"), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )

    assert response.status_code == 502
    assert "non-compliant" in response.json()["detail"]
    assert len(client.get("/api/candidates", headers=headers).json()) == before
