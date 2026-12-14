import io
import os
import tempfile
import uuid
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

test_id = uuid.uuid4().hex
test_db = Path(tempfile.gettempdir(), f"fortiv_ats_{test_id}.db").as_posix()
os.environ["DATABASE_URL"] = f"sqlite:///{test_db}"
os.environ["SUPABASE_URL"] = "https://example.supabase.co"
os.environ["SUPABASE_PUBLISHABLE_KEY"] = "test-publishable-key"
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = "test-service-role-key"
os.environ["AUTH_LOGIN_MAX_ATTEMPTS"] = "5"
os.environ["AUTH_LOGIN_IP_MAX_ATTEMPTS"] = "30"
os.environ["AUTH_LOGIN_WINDOW_SECONDS"] = "300"
os.environ["AUTH_LOGIN_BLOCK_SECONDS"] = "2"
os.environ["UPLOAD_DIR"] = Path(tempfile.gettempdir(), f"fortiv_uploads_{test_id}").as_posix()
os.environ["DEMO_SEED"] = "false"
os.environ["PUBLIC_REGISTRATION_ENABLED"] = "false"

from backend.app import main  # noqa: E402
from backend.app.database.connection import Base  # noqa: E402
from backend.app.database.init_db import initialize_database  # noqa: E402
from backend.app.models.entities import User  # noqa: E402
from backend.app.core import auth as auth_core  # noqa: E402
from backend.app.routes import users as users_routes  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from fastapi import HTTPException  # noqa: E402

app = main.app
initialize_database()
client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def clean_database():
    with main.SessionLocal() as db:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
    yield


_TEST_AUTH_USERS: dict[str, tuple[str, str]] = {}


def _test_verify_token(token: str):
    if not token.startswith("test-token:"):
        raise HTTPException(status_code=401, detail="Invalid test token")
    email = token.removeprefix("test-token:").lower()
    for auth_id, (mapped_email, _name) in _TEST_AUTH_USERS.items():
        if mapped_email == email:
            return auth_id, mapped_email
    raise HTTPException(status_code=401, detail="Unknown test user")


class _FakeAuthAdmin:
    def create_user(self, payload):
        auth_id = str(uuid.uuid4())
        email = payload["email"].lower()
        _TEST_AUTH_USERS[auth_id] = (email, payload.get("user_metadata", {}).get("name", "Test User"))
        return SimpleNamespace(user=SimpleNamespace(id=auth_id))

    def delete_user(self, auth_id):
        _TEST_AUTH_USERS.pop(str(auth_id), None)


class _FakeSupabaseClient:
    def __init__(self):
        self.auth = SimpleNamespace(admin=_FakeAuthAdmin())


auth_core.verify_supabase_access_token = _test_verify_token
users_routes.create_client = lambda *_args, **_kwargs: _FakeSupabaseClient()


@pytest.fixture(scope="module")
def headers():
    with main.SessionLocal() as db:
        user = User(
            name="Test Admin",
            email="recruiter@example.com",
            password_hash="managed-by-supabase",
            supabase_auth_id=str(uuid.uuid4()),
            role="admin",
        )
        db.add(user)
        db.commit()
        _TEST_AUTH_USERS[user.supabase_auth_id] = (user.email, user.name)
    return {"Authorization": "Bearer test-token:recruiter@example.com"}


def docx_bytes(text: str) -> bytes:
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def create_candidate(headers, name=None):
    name = name or f"Candidate {uuid.uuid4().hex[:8]}"
    response = client.post(
        "/api/candidates",
        headers=headers,
        json={"name": name, "email": f"{uuid.uuid4().hex}@example.com", "skills": ["Python"]},
    )
    assert response.status_code == 200, response.text
    return response.json()


def create_job(headers, **overrides):
    payload = {
        "title": f"Backend Engineer {uuid.uuid4().hex[:6]}",
        "department": "Engineering",
        "location": "Remote",
        "description": "Build APIs with Python and FastAPI.",
        "skills": ["Python", "FastAPI", "SQL"],
        "qualifications": "Relevant backend experience",
        "experience_min": 3,
    }
    payload.update(overrides)
    response = client.post("/api/jobs", headers=headers, json=payload)
    assert response.status_code == 200, response.text
    return response.json()
