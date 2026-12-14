from uuid import uuid4

from conftest import client
from backend.app.core.config import (
    AUTH_LOGIN_BLOCK_SECONDS,
    AUTH_LOGIN_MAX_ATTEMPTS,
    AUTH_LOGIN_WINDOW_SECONDS,
)
from backend.app.core.login_rate_limit import LoginRateLimiter
from backend.app.routes.auth import login_rate_limiter


def test_login_rate_limit_returns_429_and_expires(headers):
    login_rate_limiter.reset()
    email = f"{uuid4().hex}@example.com"
    try:
        for _ in range(AUTH_LOGIN_MAX_ATTEMPTS):
            response = client.post(
                "/api/auth/login",
                json={"email": email, "password": "incorrect-password"},
            )
            assert response.status_code == 401

        throttled = client.post(
            "/api/auth/login",
            json={"email": email, "password": "incorrect-password"},
        )
        assert throttled.status_code == 429
        assert int(throttled.headers["retry-after"]) > 0
    finally:
        login_rate_limiter.reset()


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
