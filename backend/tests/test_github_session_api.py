"""API-level test for request-scoped GitHub repository access."""

from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.db.session import session_scope
from app.models.user import User
from app.services.repositories import RepositoryService
from tests.test_repository_user_access import FakeRealGitHub


class FakeRedis:
    def close(self):
        pass


def test_session_access_is_checked_for_each_request(
    app_factory,
    monkeypatch,
):
    app = app_factory(
        AUTH_MODE="github-session",
        GITHUB_ADAPTER="mock",
        SESSION_ENCRYPTION_KEY="test-key",
    )

    monkeypatch.setattr(
        "app.services.github.session_provider.redis.Redis.from_url",
        lambda *args, **kwargs: FakeRedis(),
    )

    monkeypatch.setattr(
        "app.services.github.session_provider.GitHubSessionStore",
        lambda client, key: object(),
    )

    # The mutable list lets the test simulate GitHub revoking access.
    current_access = [frozenset({100})]

    def fake_authenticate(db, session_id, store):
        user = db.get(User, "github-test-user")
        assert user is not None

        return SimpleNamespace(
            user=user,
            visible_repository_ids=current_access[0],
        )

    monkeypatch.setattr(
        "app.services.github.session_provider.authenticate_github_session",
        fake_authenticate,
    )

    with TestClient(app) as client:
        container = app.state.container

        with session_scope(container.session_factory) as db:
            user = User(
                id="github-test-user",
                email="github-test@example.invalid",
                display_name="GitHub Test User",
                github_user_id=12345,
                is_demo_user=False,
            )
            db.add(user)
            db.flush()

            # Create two real-adapter repository records for the test.
            db.info["github_user_access"] = {
                "user_id": user.id,
                "repository_ids": frozenset({100, 200}),
            }

            service = RepositoryService(db, FakeRealGitHub())
            repositories = service.sync_repositories(user)

            repository_ids = {
                repo.github_repo_id: repo.id for repo in repositories
            }

        client.cookies.set("codesentry_session", "test-session")

        response = client.get("/api/repositories")

        assert response.status_code == 200
        visible = response.json()

        assert [repo["fullName"] for repo in visible] == [
            "example/repo-one"
        ]

        allowed = client.get(
            f"/api/repositories/{repository_ids[100]}"
        )
        denied = client.get(
            f"/api/repositories/{repository_ids[200]}"
        )

        assert allowed.status_code == 200
        assert denied.status_code == 404

        # The next request must honor the updated GitHub access list.
        current_access[0] = frozenset()

        revoked = client.get(
            f"/api/repositories/{repository_ids[100]}"
        )

        assert revoked.status_code == 404