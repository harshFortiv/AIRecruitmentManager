from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from conftest import client
from backend.app.core.config import ALGORITHM, JWT_AUDIENCE, JWT_ISSUER, JWT_SECRET


def test_protected_api_requires_login():
    response = client.get("/api/candidates")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"

    create_response = client.post(
        "/api/candidates",
        json={"name": "Unauthenticated Candidate"},
    )
    assert create_response.status_code == 401


def test_login_returns_valid_bearer_jwt(headers):
    response = client.post(
        "/api/auth/login",
        json={"email": "recruiter@example.com", "password": "secure-test-password"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    claims = jwt.decode(
        body["access_token"],
        JWT_SECRET,
        algorithms=[ALGORITHM],
        audience=JWT_AUDIENCE,
        issuer=JWT_ISSUER,
        options={"require": ["iss", "aud", "sub", "exp"]},
    )
    assert claims["iss"] == JWT_ISSUER
    assert claims["aud"] == JWT_AUDIENCE
    assert claims["sub"] == str(body["user"]["id"])
    assert claims["exp"] > datetime.now(timezone.utc).timestamp()

    authenticated = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert authenticated.status_code == 200
    assert authenticated.json()["id"] == body["user"]["id"]


def test_login_rejects_invalid_credentials(headers):
    response = client.post(
        "/api/auth/login",
        json={"email": "recruiter@example.com", "password": "incorrect-password"},
    )
    assert response.status_code == 401


def test_protected_api_rejects_invalid_and_expired_tokens(headers):
    invalid = client.get(
        "/api/candidates",
        headers={"Authorization": "Bearer not-a-valid-jwt"},
    )
    assert invalid.status_code == 401

    expired_token = jwt.encode(
        {
            "iss": JWT_ISSUER,
            "aud": JWT_AUDIENCE,
            "sub": "1",
            "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
        },
        JWT_SECRET,
        algorithm=ALGORITHM,
    )
    expired = client.get(
        "/api/candidates",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired.status_code == 401

    wrong_issuer_token = jwt.encode(
        {
            "iss": "another-application",
            "aud": JWT_AUDIENCE,
            "sub": "1",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        JWT_SECRET,
        algorithm=ALGORITHM,
    )
    wrong_issuer = client.get(
        "/api/candidates",
        headers={"Authorization": f"Bearer {wrong_issuer_token}"},
    )
    assert wrong_issuer.status_code == 401

    wrong_audience_token = jwt.encode(
        {
            "iss": JWT_ISSUER,
            "aud": "another-api",
            "sub": "1",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        JWT_SECRET,
        algorithm=ALGORITHM,
    )
    wrong_audience = client.get(
        "/api/candidates",
        headers={"Authorization": f"Bearer {wrong_audience_token}"},
    )
    assert wrong_audience.status_code == 401


def test_authenticated_recruiter_can_create_candidate(headers):
    response = client.post(
        "/api/candidates",
        headers=headers,
        json={
            "name": "Authenticated Candidate",
            "email": f"{uuid4().hex}@example.com",
            "skills": ["Python"],
        },
    )
    assert response.status_code == 200, response.text
    candidate = response.json()
    assert candidate["name"] == "Authenticated Candidate"

    deleted = client.delete(
        f"/api/candidates/{candidate['id']}",
        headers=headers,
    )
    assert deleted.status_code == 200


def test_candidate_openapi_uses_http_bearer_security():
    schema = client.get("/openapi.json").json()
    security_schemes = schema["components"]["securitySchemes"]
    bearer_name = next(
        name
        for name, definition in security_schemes.items()
        if definition.get("type") == "http" and definition.get("scheme") == "bearer"
    )
    operation_security = schema["paths"]["/api/candidates"]["post"]["security"]
    assert any(bearer_name in requirement for requirement in operation_security)


def test_database_health_executes_connectivity_check():
    response = client.get("/api/health/database")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_first_user_setup_and_setup_lockout(headers):
    assert client.get("/api/auth/setup-status").json() == {
        "setup_required": False,
        "registration_enabled": False,
    }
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


def test_recruiter_registration_after_workspace_setup(headers, monkeypatch):
    from backend.app.routes import auth as auth_routes

    monkeypatch.setattr(auth_routes, "PUBLIC_REGISTRATION_ENABLED", True)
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


def test_public_registration_is_disabled_by_default():
    response = client.post(
        "/api/auth/register",
        json={"name": "Uninvited User", "email": "uninvited@example.com", "password": "another-secure-password"},
    )
    assert response.status_code == 403
