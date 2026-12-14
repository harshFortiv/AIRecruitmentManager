import httpx
import pytest
from fastapi import HTTPException

from backend.app.ai import gemini_client


def test_gemini_timeout_is_reported_without_request_details(monkeypatch):
    test_key = "test-key-not-a-real-secret"
    monkeypatch.setenv("GEMINI_API_KEY", test_key)

    def timeout(*_args, **_kwargs):
        raise httpx.ReadTimeout("request timed out")

    monkeypatch.setattr(gemini_client.httpx, "post", timeout)
    with pytest.raises(HTTPException) as error:
        gemini_client.gemini_json("test prompt")

    assert error.value.status_code == 502
    assert test_key not in error.value.detail


def test_gemini_provider_error_is_sanitized(monkeypatch):
    test_key = "test-key-not-a-real-secret"
    monkeypatch.setenv("GEMINI_API_KEY", test_key)

    def provider_error(*_args, **_kwargs):
        request = httpx.Request("POST", "https://example.invalid/generate")
        response = httpx.Response(503, request=request)
        raise httpx.HTTPStatusError("provider unavailable", request=request, response=response)

    monkeypatch.setattr(gemini_client.httpx, "post", provider_error)
    with pytest.raises(HTTPException) as error:
        gemini_client.gemini_json("test prompt")

    assert error.value.status_code == 502
    assert test_key not in error.value.detail
