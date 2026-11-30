"""Tests for GitHub authorization-code exchange."""

from __future__ import annotations

import httpx
import pytest

from app.services.github.oauth_exchange import (
    OAuthExchangeError,
    exchange_authorization_code,
)


def exchange():
    return exchange_authorization_code(
        client_id="test-client-id",
        client_secret="test-client-secret",
        callback_url="http://localhost:8000/api/auth/github/callback",
        code="test-authorization-code",
        code_verifier="test-code-verifier",
    )


def test_successful_exchange(monkeypatch):
    captured = {}

    def fake_post(url, **kwargs):
        captured["url"] = url
        captured["data"] = kwargs["data"]

        return httpx.Response(
            200,
            json={
                "access_token": "test-access-token",
                "token_type": "bearer",
                "expires_in": 28800,
                "refresh_token": "test-refresh-token",
                "refresh_token_expires_in": 100000,
            },
        )

    monkeypatch.setattr(
        "app.services.github.oauth_exchange.httpx.post",
        fake_post,
    )

    token = exchange()

    assert captured["url"] == "https://github.com/login/oauth/access_token"
    assert captured["data"]["code_verifier"] == "test-code-verifier"
    assert token.access_token == "test-access-token"
    assert token.expires_in == 28800

    assert "test-access-token" not in repr(token)
    assert "test-refresh-token" not in repr(token)


def test_github_error_response_is_rejected(monkeypatch):
    def fake_post(url, **kwargs):
        return httpx.Response(
            200,
            json={"error": "bad_verification_code"},
        )

    monkeypatch.setattr(
        "app.services.github.oauth_exchange.httpx.post",
        fake_post,
    )

    with pytest.raises(OAuthExchangeError):
        exchange()


def test_missing_access_token_is_rejected(monkeypatch):
    def fake_post(url, **kwargs):
        return httpx.Response(200, json={"token_type": "bearer"})

    monkeypatch.setattr(
        "app.services.github.oauth_exchange.httpx.post",
        fake_post,
    )

    with pytest.raises(OAuthExchangeError):
        exchange()


def test_timeout_is_reported_without_exposing_secrets(monkeypatch):
    def fake_post(url, **kwargs):
        raise httpx.ConnectTimeout("connection timed out")

    monkeypatch.setattr(
        "app.services.github.oauth_exchange.httpx.post",
        fake_post,
    )

    with pytest.raises(OAuthExchangeError) as exc_info:
        exchange()

    assert "test-client-secret" not in str(exc_info.value)
    assert "test-authorization-code" not in str(exc_info.value)