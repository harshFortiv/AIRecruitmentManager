import os
from pathlib import Path
from dotenv import load_dotenv
from functools import lru_cache
from pathlib import PurePosixPath
from uuid import uuid4

from supabase import Client, create_client

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")


class SupabaseConfigurationError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """
    Server-side Supabase client.
    Uses the service-role key for privileged Storage operations.
    """

    url = os.getenv("SUPABASE_URL")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

    if not url or not service_key:
        raise SupabaseConfigurationError(
            "Configure SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY."
        )

    return create_client(url, service_key)


def get_bucket_name() -> str:
    return os.getenv(
        "SUPABASE_RESUME_BUCKET",
        "candidate-resumes",
    )


def upload_resume(
    file_bytes: bytes,
    original_filename: str,
    candidate_id: str,
    content_type: str = "application/octet-stream",
) -> str:

    if not file_bytes:
        raise ValueError("Cannot upload an empty file.")

    suffix = PurePosixPath(original_filename).suffix.lower()

    if suffix not in {".pdf", ".docx"}:
        raise ValueError("Only PDF and DOCX resumes are supported.")

    safe_id = "".join(
        c for c in str(candidate_id)
        if c.isalnum() or c in "-_"
    )

    if not safe_id:
        raise ValueError("Invalid candidate ID.")

    object_path = f"{safe_id}/{uuid4().hex}{suffix}"

    get_supabase_client().storage.from_(
        get_bucket_name()
    ).upload(
        path=object_path,
        file=file_bytes,
        file_options={
            "content-type": content_type,
            "upsert": "false",
        },
    )

    return object_path


def create_resume_signed_url(
    object_path: str,
    expires_in: int = 300,
) -> str:

    if not object_path or object_path.startswith("/"):
        raise ValueError("Invalid storage object path.")

    result = get_supabase_client().storage.from_(
        get_bucket_name()
    ).create_signed_url(
        path=object_path,
        expires_in=expires_in,
    )

    return result["signedURL"]


def delete_resume(object_path: str) -> None:

    if not object_path or object_path.startswith("/"):
        raise ValueError("Invalid storage object path.")

    get_supabase_client().storage.from_(
        get_bucket_name()
    ).remove([object_path])