from conftest import client, create_candidate


def test_candidate_resume_upload_validation_and_email_draft_persistence(headers):
    candidate = create_candidate(headers)
    bad_resume = client.post(
        f"/api/candidates/{candidate['id']}/resume",
        headers=headers,
        files={"file": ("resume.txt", b"not a resume", "text/plain")},
    )
    assert bad_resume.status_code == 415
    draft = client.post(
        "/api/email-drafts",
        headers=headers,
        json={"recipient": "first@example.com, second@example.com", "subject": "Interview", "body": "Hello"},
    )
    assert draft.status_code == 200
    assert draft.json()["recipient"] == "first@example.com, second@example.com"
    updated = client.patch(
        f"/api/email-drafts/{draft.json()['id']}",
        headers=headers,
        json={"recipient": "first@example.com", "subject": "Updated", "body": "Updated draft"},
    )
    assert updated.status_code == 200
    assert updated.json()["subject"] == "Updated"
    not_sent = client.post(f"/api/email-drafts/{draft.json()['id']}/send", headers=headers)
    assert not_sent.status_code == 501
    assert "no email was sent" in not_sent.json()["detail"]
