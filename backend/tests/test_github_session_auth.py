"""Tests for GitHub session authentication."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.core.errors import ServiceUnavailableError, UnauthorizedError
from app.services.github.session_auth import authenticate_github_session
from app.services.github.user_access import GitHubUserAccessError
from app.services.github.user_identity import GitHubIdentityError


class FakeSessionStore:
    def __init__(self, session):
        self.session = session

    def get(self, session_id):
        return self.session


def test_authenticates_session_and_returns_current_access(monkeypatch):
    session = SimpleNamespace(
        github_user_id=12345,
        access_token="test-token",
    )
    user = SimpleNamespace(id="local-user")

    monkeypatch.setattr(
        "app.services.github.session_auth.get_github_user_identity",
        lambda token: SimpleNamespace(github_user_id=12345),
    )
    monkeypatch.setattr(
        "app.services.github.session_auth.get_provisioned_github_user",
        lambda db, user_id: user,
    )
    monkeypatch.setattr(
        "app.services.github.session_auth.get_user_visible_repository_ids",
        lambda token: {100, 200},
    )

    result = authenticate_github_session(
        object(),
        "session-id",
        FakeSessionStore(session),
    )

    assert result.user is user
    assert result.visible_repository_ids == frozenset({100, 200})


def test_missing_session_is_rejected():
    with pytest.raises(UnauthorizedError):
        authenticate_github_session(
            object(),
            "missing-session",
            FakeSessionStore(None),
        )


def test_session_identity_mismatch_is_rejected(monkeypatch):
    session = SimpleNamespace(
        github_user_id=12345,
        access_token="test-token",
    )

    monkeypatch.setattr(
        "app.services.github.session_auth.get_github_user_identity",
        lambda token: SimpleNamespace(github_user_id=99999),
    )

    with pytest.raises(UnauthorizedError, match="does not match"):
        authenticate_github_session(
            object(),
            "session-id",
            FakeSessionStore(session),
        )


def test_github_identity_failure_is_rejected(monkeypatch):
    session = SimpleNamespace(
        github_user_id=12345,
        access_token="test-token",
    )

    def fail_identity(token):
        raise GitHubIdentityError("GitHub request failed")

    monkeypatch.setattr(
        "app.services.github.session_auth.get_github_user_identity",
        fail_identity,
    )

    with pytest.raises(UnauthorizedError):
        authenticate_github_session(
            object(),
            "session-id",
            FakeSessionStore(session),
        )


def test_repository_access_failure_is_not_treated_as_empty(monkeypatch):
    session = SimpleNamespace(
        github_user_id=12345,
        access_token="test-token",
    )
    user = SimpleNamespace(id="local-user")

    monkeypatch.setattr(
        "app.services.github.session_auth.get_github_user_identity",
        lambda token: SimpleNamespace(github_user_id=12345),
    )
    monkeypatch.setattr(
        "app.services.github.session_auth.get_provisioned_github_user",
        lambda db, user_id: user,
    )

    def fail_access(token):
        raise GitHubUserAccessError("GitHub request failed")

    monkeypatch.setattr(
        "app.services.github.session_auth.get_user_visible_repository_ids",
        fail_access,
    )

    with pytest.raises(ServiceUnavailableError):
        authenticate_github_session(
            object(),
            "session-id",
            FakeSessionStore(session),
        )