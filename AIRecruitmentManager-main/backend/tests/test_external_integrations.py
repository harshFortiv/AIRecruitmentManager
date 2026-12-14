import os
import time
from urllib.parse import quote
from uuid import uuid4

import httpx
import pytest

from backend.app.ai.gemini_client import gemini_json
from backend.app.core.supabase import (
    create_resume_signed_url,
    delete_resume,
    get_bucket_name,
    get_supabase_client,
    upload_resume,
)


_RUN_SUPABASE = os.getenv("RUN_SUPABASE_INTEGRATION_TESTS", "").lower() == "true"
_SUPABASE_READY = bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_ROLE_KEY"))
_RUN_GEMINI = os.getenv("RUN_GEMINI_INTEGRATION_TESTS", "").lower() == "true"
_GEMINI_READY = bool(os.getenv("GEMINI_API_KEY"))


@pytest.mark.skipif(
    not (_RUN_SUPABASE and _SUPABASE_READY),
    reason="Set RUN_SUPABASE_INTEGRATION_TESTS=true and configure Supabase Storage credentials.",
)
def test_supabase_private_resume_upload_replacement_signed_access_expiry_and_delete():
    supabase_url = os.environ["SUPABASE_URL"].rstrip("/")
    bucket = get_bucket_name()
    candidate_id = f"integration-{uuid4().hex}"
    first_bytes = b"Fortiv disposable integration-test resume v1"
    replacement_bytes = b"Fortiv disposable integration-test resume v2"
    first_path = None
    replacement_path = None

    try:
        first_path = upload_resume(
            first_bytes,
            "integration-resume.docx",
            candidate_id,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        first_signed_url = create_resume_signed_url(first_path, expires_in=30)

        replacement_path = upload_resume(
            replacement_bytes,
            "integration-resume.docx",
            candidate_id,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        delete_resume(first_path)
        first_path = None

        public_url = (
            f"{supabase_url}/storage/v1/object/{quote(bucket, safe='')}/"
            f"{quote(replacement_path, safe='/')}"
        )
        public_response = httpx.get(public_url, timeout=20)
        assert public_response.status_code in {400, 401, 403, 404}

        signed_url = create_resume_signed_url(replacement_path, expires_in=5)
        response = httpx.get(signed_url, timeout=20)
        assert response.status_code == 200
        assert response.content == replacement_bytes

        old_signed_response = httpx.get(first_signed_url, timeout=20)
        assert old_signed_response.status_code in {400, 401, 403, 404}

        time.sleep(6)
        expired_response = httpx.get(signed_url, timeout=20)
        assert expired_response.status_code in {400, 401, 403, 404}

        deletion_url = create_resume_signed_url(replacement_path, expires_in=30)
        delete_resume(replacement_path)
        replacement_path = None
        deleted_response = httpx.get(deletion_url, timeout=20)
        assert deleted_response.status_code in {400, 401, 403, 404}
    except Exception as exc:
        pytest.fail(
            f"Supabase Storage integration failed ({type(exc).__name__}).",
            pytrace=False,
        )
    finally:
        for object_path in (first_path, replacement_path):
            if object_path:
                try:
                    delete_resume(object_path)
                except Exception as exc:
                    pytest.fail(
                        f"Supabase test-object cleanup failed ({type(exc).__name__}).",
                        pytrace=False,
                    )


@pytest.mark.skipif(
    not (_RUN_GEMINI and _GEMINI_READY),
    reason="Set RUN_GEMINI_INTEGRATION_TESTS=true and configure GEMINI_API_KEY.",
)
def test_gemini_live_api_connectivity():
    response = gemini_json('Return only this JSON object: {"connectivity":"ok"}')
    assert response.get("connectivity") == "ok"
