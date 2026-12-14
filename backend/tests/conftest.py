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
os.environ["JWT_SECRET"] = "test-only-signing-secret-that-is-long-enough"
os.environ["ALGORITHM"] = "HS256"
os.environ["JWT_AUDIENCE"] = "fortiv-tests"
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


@pytest.fixture(scope="module")
def headers():
    status = client.get("/api/auth/setup-status")
    assert status.status_code == 200
    if status.json()["setup_required"]:
        response = client.post(
            "/api/auth/setup",
            json={"name": "Test Recruiter", "email": "recruiter@example.com", "password": "secure-test-password"},
        )
    else:
        response = client.post(
            "/api/auth/login",
            json={"email": "recruiter@example.com", "password": "secure-test-password"},
        )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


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
