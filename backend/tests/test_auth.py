from uuid import uuid4

from conftest import client


def test_protected_api_requires_supabase_bearer_token():
    response = client.get("/api/candidates")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_supabase_token_resolves_existing_local_profile(headers):
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "recruiter@example.com"


def test_invalid_supabase_token_is_rejected():
    response = client.get("/api/candidates", headers={"Authorization": "Bearer invalid-token"})
    assert response.status_code == 401


def test_unlinked_supabase_identity_cannot_access_workspace(headers):
    from conftest import _TEST_AUTH_USERS
    _TEST_AUTH_USERS["unlinked-auth-id"] = ("unlinked@example.com", "Unlinked User")
    response = client.get("/api/candidates", headers={"Authorization": "Bearer test-token:unlinked@example.com"})
    assert response.status_code == 403


def test_local_password_login_and_public_registration_are_disabled():
    login = client.post("/api/auth/login", json={"email": "recruiter@example.com", "password": "old-password"})
    assert login.status_code == 410
    register = client.post("/api/auth/register", json={"name": "New User", "email": "new@example.com", "password": "long-enough-password"})
    assert register.status_code == 403


def test_authenticated_recruiter_can_create_candidate(headers):
    response = client.post(
        "/api/candidates",
        headers=headers,
        json={"name": "Authenticated Candidate", "email": f"{uuid4().hex}@example.com", "skills": ["Python"]},
    )
    assert response.status_code == 200, response.text
    candidate = response.json()
    assert candidate["name"] == "Authenticated Candidate"
    assert client.delete(f"/api/candidates/{candidate['id']}", headers=headers).status_code == 200


def test_candidate_openapi_uses_http_bearer_security():
    schema = client.get("/openapi.json").json()
    security_schemes = schema["components"]["securitySchemes"]
    bearer_name = next(name for name, definition in security_schemes.items() if definition.get("type") == "http" and definition.get("scheme") == "bearer")
    assert any(bearer_name in requirement for requirement in schema["paths"]["/api/candidates"]["post"]["security"])


def test_setup_endpoints_are_disabled():
    assert client.get("/api/auth/setup-status").json()["provider"] == "supabase"
    assert client.post("/api/auth/setup", json={}).status_code == 410
