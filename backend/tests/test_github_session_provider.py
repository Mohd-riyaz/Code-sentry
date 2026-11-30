"""Tests for the GitHub session identity provider."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from starlette.requests import Request

from app.core.errors import UnauthorizedError
from app.services.github.session_provider import (
    GitHubSessionIdentityProvider,
)


def make_request(cookie: str | None = None) -> Request:
    headers = []

    if cookie is not None:
        headers.append(
            (b"cookie", f"codesentry_session={cookie}".encode("ascii"))
        )

    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/repositories",
            "headers": headers,
        }
    )


class FakeRedis:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def test_provider_sets_user_specific_access_context(monkeypatch):
    fake_redis = FakeRedis()
    user = SimpleNamespace(id="user-1")

    monkeypatch.setattr(
        "app.services.github.session_provider.redis.Redis.from_url",
        lambda *args, **kwargs: fake_redis,
    )

    monkeypatch.setattr(
        "app.services.github.session_provider.GitHubSessionStore",
        lambda client, key: object(),
    )

    monkeypatch.setattr(
        "app.services.github.session_provider.authenticate_github_session",
        lambda db, session_id, store: SimpleNamespace(
            user=user,
            visible_repository_ids=frozenset({100, 200}),
        ),
    )

    settings = SimpleNamespace(
        redis_url="redis://localhost:6379/0",
        session_encryption_key="test-key",
    )
    db = SimpleNamespace(info={})

    result = GitHubSessionIdentityProvider().authenticate(
        make_request("test-session"),
        settings,
        db,
    )

    assert result.user is user
    assert result.is_demo is False
    assert db.info["github_user_access"] == {
        "user_id": "user-1",
        "repository_ids": frozenset({100, 200}),
    }
    assert fake_redis.closed is True


def test_missing_cookie_clears_old_access_context():
    settings = SimpleNamespace(
        redis_url="redis://localhost:6379/0",
        session_encryption_key="test-key",
    )
    db = SimpleNamespace(
        info={
            "github_user_access": {
                "user_id": "old-user",
                "repository_ids": frozenset({999}),
            }
        }
    )

    with pytest.raises(UnauthorizedError):
        GitHubSessionIdentityProvider().authenticate(
            make_request(),
            settings,
            db,
        )

    assert "github_user_access" not in db.info