from conftest import client


def test_protected_api_requires_login():
    assert client.get("/api/candidates").status_code == 401


def test_first_user_setup_and_setup_lockout(headers):
    assert client.get("/api/auth/setup-status").json() == {"setup_required": False}
    denied = client.post(
        "/api/auth/setup",
        json={"name": "Other Admin", "email": "other@example.com", "password": "another-secure-password"},
    )
    assert denied.status_code == 409
    assert client.get("/api/candidates", headers=headers).status_code == 200
    assert client.get("/api/candidates", headers=headers).json() == []
    assert client.get("/api/jobs", headers=headers).json() == []
    assert client.get("/api/questions", headers=headers).json() == []
    assert client.get("/api/email-templates", headers=headers).json() == []
    user = client.get("/api/auth/me", headers=headers)
    assert user.status_code == 200
    assert user.json()["email"] == "recruiter@example.com"


def test_recruiter_registration_after_workspace_setup(headers):
    response = client.post(
        "/api/auth/register",
        json={"name": "Second Recruiter", "email": "second@example.com", "password": "another-secure-password"},
    )
    assert response.status_code == 200
    assert response.json()["user"]["role"] == "recruiter"

    duplicate = client.post(
        "/api/auth/register",
        json={"name": "Duplicate Recruiter", "email": "second@example.com", "password": "another-secure-password"},
    )
    assert duplicate.status_code == 409
