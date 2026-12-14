from uuid import uuid4

from conftest import client
from backend.app.core.config import (
    AUTH_LOGIN_BLOCK_SECONDS,
    AUTH_LOGIN_MAX_ATTEMPTS,
    AUTH_LOGIN_WINDOW_SECONDS,
)
from backend.app.core.login_rate_limit import LoginRateLimiter
from backend.app.routes.auth import login_rate_limiter


def test_legacy_local_login_endpoint_is_disabled():
    response = client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": "not-used-anymore"},
    )
    assert response.status_code == 410


def test_rate_limiter_block_is_temporary_and_success_resets_email_attempts():
    clock = [100.0]
    limiter = LoginRateLimiter(
        max_email_attempts=2,
        max_ip_attempts=10,
        window_seconds=AUTH_LOGIN_WINDOW_SECONDS,
        block_seconds=AUTH_LOGIN_BLOCK_SECONDS,
        clock=lambda: clock[0],
    )
    limiter.record_failure("person@example.com", "127.0.0.1")
    limiter.record_failure("person@example.com", "127.0.0.1")
    assert limiter.retry_after("PERSON@example.com", "127.0.0.1") == AUTH_LOGIN_BLOCK_SECONDS

    clock[0] += AUTH_LOGIN_BLOCK_SECONDS + 1
    assert limiter.retry_after("person@example.com", "127.0.0.1") is None

    limiter.record_failure("person@example.com", "127.0.0.1")
    limiter.record_success("person@example.com")
    assert limiter.retry_after("person@example.com", "127.0.0.1") is None
