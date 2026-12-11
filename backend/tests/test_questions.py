from backend.app.routes import questions
from conftest import client, create_job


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
