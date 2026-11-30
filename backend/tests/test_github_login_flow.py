"""Local integration test for the GitHub session flow.

GitHub responses are simulated. Redis and the test database are real local
services; no GitHub credentials are required.
"""

from __future__ import annotations

import os
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from redis import Redis

from app.db.session import session_scope
from app.models.patch import Patch
from app.models.repository import PullRequest
from app.models.review import Finding, ReviewRun
from app.models.user import User
from app.services.github.oauth_attempts import OAuthAttemptStore
from app.services.github.oauth_exchange import GitHubUserToken
from app.services.github.user_sessions import GitHubSessionStore
from app.services.repositories import RepositoryService
from tests.test_repository_user_access import FakeRealGitHub


CALLBACK = "http://localhost:8000/api/auth/github/callback"


def test_login_access_revocation_and_logout(app_factory, monkeypatch):
    redis_url = os.environ.get("CODESENTRY_TEST_REDIS_URL")

    if not redis_url:
        pytest.skip(
            "Set CODESENTRY_TEST_REDIS_URL for this test."
        )

    redis_client = Redis.from_url(redis_url)
    redis_client.ping()

    encryption_key = Fernet.generate_key().decode("ascii")
    current_access = [frozenset({100})]

    app = app_factory(
        ENVIRONMENT="local",
        AUTH_MODE="github-session",
        GITHUB_ADAPTER="mock",
        GITHUB_LOGIN_TEST_ENABLED="true",
        GITHUB_CLIENT_ID="test-client-id",
        GITHUB_CLIENT_SECRET="test-secret",
        GITHUB_USER_CALLBACK_URL=CALLBACK,
        SESSION_ENCRYPTION_KEY=encryption_key,
        REDIS_URL=redis_url,
    )

    # The callback uses a simulated GitHub token response.
    monkeypatch.setattr(
        "app.api.routes.github_login.exchange_authorization_code",
        lambda **kwargs: GitHubUserToken(
            access_token="fake-user-access-token",
            expires_in=300,
        ),
    )

    # The callback uses a simulated verified GitHub identity.
    monkeypatch.setattr(
        "app.api.routes.github_login.get_github_user_identity",
        lambda token, **kwargs: SimpleNamespace(
            github_user_id=12345,
            login="test-user",
            display_name="Test User",
        ),
    )

    # Each authenticated request checks identity and current access.
    monkeypatch.setattr(
        "app.services.github.session_auth.get_github_user_identity",
        lambda token: SimpleNamespace(
            github_user_id=12345,
        ),
    )

    monkeypatch.setattr(
        "app.services.github.session_auth.get_user_visible_repository_ids",
        lambda token: set(current_access[0]),
    )

    state = None
    session_id = None

    try:
        with TestClient(app) as client:
            container = app.state.container

            with session_scope(container.session_factory) as db:
                user = User(
                    id="github-flow-user",
                    email="github-flow@example.invalid",
                    display_name="GitHub Flow User",
                    github_login="test-user",
                    github_user_id=12345,
                    is_demo_user=False,
                )
                db.add(user)
                db.flush()

                # Prepare two repository records for the test.
                db.info["github_user_access"] = {
                    "user_id": user.id,
                    "repository_ids": frozenset({100, 200}),
                }

                service = RepositoryService(db, FakeRealGitHub())
                repositories = service.sync_repositories(user)

                repo_ids = {
                    repo.github_repo_id: repo.id
                    for repo in repositories
                }

                # Create a pull request in repository 100.
                db.add(
                    PullRequest(
                        id="flow-pr",
                        repository_id=repo_ids[100],
                        number=1,
                        title="Test PR",
                        base_branch="main",
                        head_branch="test",
                        base_sha="a" * 40,
                        head_sha="b" * 40,
                        author="test-user",
                        is_mock=False,
                    )
                )
                db.flush()

                # Create a review linked to that pull request.
                db.add(
                    ReviewRun(
                        id="flow-review",
                        repository_id=repo_ids[100],
                        pull_request_id="flow-pr",
                        pr_number=1,
                        base_sha="a" * 40,
                        head_sha="b" * 40,
                        status="completed",
                        triggered_by="github-flow@example.invalid",
                    )
                )
                db.flush()

                # Create a finding linked to the review.
                db.add(
                    Finding(
                        id="flow-finding",
                        review_run_id="flow-review",
                        source="static-analysis",
                        severity="low",
                        title="Test finding",
                        description="Test finding",
                        file_path="example.py",
                        dedupe_key="flow-finding-key",
                    )
                )
                db.flush()

                # Create a patch linked to the finding and review.
                db.add(
                    Patch(
                        id="flow-patch",
                        finding_id="flow-finding",
                        review_run_id="flow-review",
                        base_sha="a" * 40,
                        head_sha="b" * 40,
                        unified_diff="test patch",
                        created_by="github-flow-user",
                    )
                )
                db.flush()

            # Without a session, protected endpoints must reject the request.
            assert client.get("/api/me").status_code == 401

            # Start the GitHub authorization flow.
            start = client.get(
                "/api/auth/github/login",
                follow_redirects=False,
            )

            assert start.status_code == 302

            state = parse_qs(
                urlsplit(start.headers["location"]).query
            )["state"][0]

            # Simulate GitHub redirecting back with an authorization code.
            callback = client.get(
                "/api/auth/github/callback",
                params={
                    "code": "fake-authorization-code",
                    "state": state,
                },
                follow_redirects=False,
            )

            assert callback.status_code == 302

            session_id = client.cookies.get("codesentry_session")
            assert session_id is not None

            current_user = client.get("/api/me")

            assert current_user.status_code == 200
            assert current_user.json()["id"] == "github-flow-user"

            # The user can access repository 100, but not repository 200.
            assert (
                client.get(
                    f"/api/repositories/{repo_ids[100]}"
                ).status_code
                == 200
            )

            assert (
                client.get(
                    f"/api/repositories/{repo_ids[200]}"
                ).status_code
                == 404
            )

            # Records in the allowed repository are initially accessible.
            assert client.get("/api/reviews/flow-review").status_code == 200
            assert client.get("/api/findings/flow-finding").status_code == 200
            assert client.get("/api/patches/flow-patch").status_code == 200

            # Simulate GitHub revoking the user's repository access.
            current_access[0] = frozenset()

            assert (
                client.get(
                    f"/api/repositories/{repo_ids[100]}"
                ).status_code
                == 404
            )

            assert client.get("/api/reviews/flow-review").status_code == 404
            assert client.get("/api/findings/flow-finding").status_code == 404
            assert client.get("/api/patches/flow-patch").status_code == 404

            # Sign out using an allowed frontend origin.
            allowed_origin = app.state.settings.cors_origin_list[0]

            logout = client.post(
                "/api/auth/github/logout",
                headers={"Origin": allowed_origin},
            )

            assert logout.status_code == 204

            # The session must no longer authorize the user.
            assert client.get("/api/me").status_code == 401

    finally:
        # Remove only Redis keys created by this test.
        if state is not None:
            redis_client.delete(
                OAuthAttemptStore._key(state)
            )

        if session_id is not None:
            store = GitHubSessionStore(
                redis_client,
                encryption_key,
            )
            store.revoke(session_id)

        redis_client.close()

def test_first_login_creates_user_and_starts_session(app_factory, monkeypatch):
    """A verified new GitHub user can sign in without pre-provisioning."""
    redis_url = os.environ.get("CODESENTRY_TEST_REDIS_URL")

    if not redis_url:
        pytest.skip("Set CODESENTRY_TEST_REDIS_URL for this test.")

    redis_client = Redis.from_url(redis_url)
    redis_client.ping()

    encryption_key = Fernet.generate_key().decode("ascii")
    github_user_id = 987654321

    app = app_factory(
        ENVIRONMENT="local",
        AUTH_MODE="github-session",
        GITHUB_ADAPTER="mock",
        GITHUB_LOGIN_TEST_ENABLED="true",
        GITHUB_CLIENT_ID="test-client-id",
        GITHUB_CLIENT_SECRET="test-secret",
        GITHUB_USER_CALLBACK_URL=CALLBACK,
        SESSION_ENCRYPTION_KEY=encryption_key,
        REDIS_URL=redis_url,
    )

    monkeypatch.setattr(
        "app.api.routes.github_login.exchange_authorization_code",
        lambda **kwargs: GitHubUserToken(
            access_token="fake-new-user-token",
            expires_in=300,
        ),
    )

    monkeypatch.setattr(
        "app.api.routes.github_login.get_github_user_identity",
        lambda token, **kwargs: SimpleNamespace(
            github_user_id=github_user_id,
            login="new-flow-user",
            display_name="New Flow User",
        ),
    )

    monkeypatch.setattr(
        "app.services.github.session_auth.get_github_user_identity",
        lambda token: SimpleNamespace(github_user_id=github_user_id),
    )

    monkeypatch.setattr(
        "app.services.github.session_auth.get_user_visible_repository_ids",
        lambda token: set(),
    )

    state = None
    session_id = None

    try:
        with TestClient(app) as client:
            # Confirm this GitHub identity has not been provisioned.
            with session_scope(app.state.container.session_factory) as db:
                assert db.get(User, f"github-{github_user_id}") is None

            assert client.get("/api/me").status_code == 401

            start = client.get(
                "/api/auth/github/login",
                follow_redirects=False,
            )
            assert start.status_code == 302

            state = parse_qs(
                urlsplit(start.headers["location"]).query
            )["state"][0]

            callback = client.get(
                "/api/auth/github/callback",
                params={
                    "code": "fake-authorization-code",
                    "state": state,
                },
                follow_redirects=False,
            )
            assert callback.status_code == 302

            session_id = client.cookies.get("codesentry_session")
            assert session_id is not None

            # A fresh database session must see the committed user.
            with session_scope(app.state.container.session_factory) as db:
                user = db.get(User, f"github-{github_user_id}")
                assert user is not None
                assert user.github_user_id == github_user_id
                assert user.github_login == "new-flow-user"
                assert user.is_demo_user is False

            current_user = client.get("/api/me")
            assert current_user.status_code == 200
            assert current_user.json()["id"] == f"github-{github_user_id}"

            allowed_origin = app.state.settings.cors_origin_list[0]
            logout = client.post(
                "/api/auth/github/logout",
                headers={"Origin": allowed_origin},
            )
            assert logout.status_code == 204
            assert client.get("/api/me").status_code == 401

    finally:
        if state is not None:
            redis_client.delete(OAuthAttemptStore._key(state))

        if session_id is not None:
            store = GitHubSessionStore(redis_client, encryption_key)
            store.revoke(session_id)

        redis_client.close()