"""Tests for GitHub user-token identity lookup."""

from __future__ import annotations

import httpx
import pytest

from app.services.github.user_identity import (
    GitHubIdentityError,
    get_github_user_identity,
)


def test_reads_github_user_identity(monkeypatch):
    def fake_get(url, **kwargs):
        assert url == "https://api.github.com/user"
        assert kwargs["headers"]["Authorization"] == "Bearer test-token"

        return httpx.Response(
            200,
            json={
                "id": 12345,
                "login": "example-user",
                "name": "Example User",
            },
        )

    monkeypatch.setattr(
        "app.services.github.user_identity.httpx.get",
        fake_get,
    )

    identity = get_github_user_identity("test-token")

    assert identity.github_user_id == 12345
    assert identity.login == "example-user"
    assert identity.display_name == "Example User"


def test_rejects_invalid_token_response(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(401, json={"message": "Bad credentials"})

    monkeypatch.setattr(
        "app.services.github.user_identity.httpx.get",
        fake_get,
    )

    with pytest.raises(GitHubIdentityError, match="HTTP 401"):
        get_github_user_identity("test-token")


def test_rejects_missing_user_id(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(200, json={"login": "example-user"})

    monkeypatch.setattr(
        "app.services.github.user_identity.httpx.get",
        fake_get,
    )

    with pytest.raises(GitHubIdentityError, match="invalid user identity"):
        get_github_user_identity("test-token")


def test_network_error_does_not_expose_token(monkeypatch):
    def fake_get(url, **kwargs):
        raise httpx.ConnectTimeout("connection timed out")

    monkeypatch.setattr(
        "app.services.github.user_identity.httpx.get",
        fake_get,
    )

    with pytest.raises(GitHubIdentityError) as exc_info:
        get_github_user_identity("secret-test-token")

    assert "secret-test-token" not in str(exc_info.value)