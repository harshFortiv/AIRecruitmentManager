from backend.app.routes import emails
from conftest import client, create_job


def test_email_ai_generation_is_a_draft_and_does_not_send_or_save(headers, monkeypatch):
    job = create_job(headers, title="Email Context Engineer")
    prompts = []
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-used-by-mock")
    monkeypatch.setattr(
        emails,
        "gemini_json",
        lambda prompt: prompts.append(prompt) or {
            "subject": "Interview for {{job_title}}",
            "body": "Hello {{candidate_name}}, let's discuss {{job_title}}.",
        },
    )
    before = len(client.get("/api/email-drafts", headers=headers).json())
    generated = client.post(
        "/api/email-drafts/generate",
        headers=headers,
        json={"purpose": "Invite a candidate to an initial interview", "job_id": job["id"]},
    )
    assert generated.status_code == 200
    assert generated.json()["subject"] == "Interview for {{job_title}}"
    assert job["description"] in prompts[0]
    assert len(client.get("/api/email-drafts", headers=headers).json()) == before
