from conftest import client, create_candidate


def test_ask_ai_search_and_summary_use_local_database_records(headers, monkeypatch):
    candidate = create_candidate(headers, "Avery Database")
    client.patch(
        f"/api/candidates/{candidate['id']}",
        headers=headers,
        json={"skills": ["Python", "FastAPI"], "experience": 6, "title": "API Engineer"},
    )
    monkeypatch.setenv("GEMINI_API_KEY", "configured-but-not-used-for-private-candidate-data")
    search = client.post(
        "/api/ai/ask",
        headers=headers,
        json={"prompt": "Find candidates with Python and FastAPI experience"},
    )
    assert search.status_code == 200
    assert search.json()["provider"] == "database"
    assert "Avery Database" in search.json()["answer"]
    summary = client.post(
        "/api/ai/ask",
        headers=headers,
        json={"prompt": "Summarize Avery Database"},
    )
    assert summary.status_code == 200
    assert summary.json()["provider"] == "database"
    assert "6 years of experience" in summary.json()["answer"]
