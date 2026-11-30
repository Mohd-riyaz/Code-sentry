"""Mock GitHub adapter behavior: repositories, PRs, files, and errors."""

from __future__ import annotations

import pytest


def test_list_repositories_returns_seeded_mock_data(client):
    response = client.get("/api/repositories")

    assert response.status_code == 200

    repos = response.json()

    assert len(repos) == 4
    assert all(repo["isMock"] for repo in repos)
    assert {repo["id"] for repo in repos} == {
        "repo-1",
        "repo-2",
        "repo-3",
        "repo-4",
    }
    assert response.headers["X-Total-Count"] == "4"


def test_repository_pagination(client):
    response = client.get(
        "/api/repositories",
        params={"limit": 2, "offset": 1},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.headers["X-Total-Count"] == "4"


def test_get_single_repository(client):
    response = client.get("/api/repositories/repo-1")

    assert response.status_code == 200

    body = response.json()

    assert body["fullName"] == "acme/codesentry-core"
    assert body["visibility"] == "private"


def test_unknown_repository_is_404(client):
    response = client.get("/api/repositories/repo-does-not-exist")

    assert response.status_code == 404


def test_list_pull_requests(client):
    response = client.get("/api/repositories/repo-1/pull-requests")

    assert response.status_code == 200

    pull_requests = response.json()

    assert [pr["number"] for pr in pull_requests] == [247, 245]
    assert all(pr["repositoryId"] == "repo-1" for pr in pull_requests)


def test_pull_request_detail_includes_changed_files(client):
    response = client.get("/api/repositories/repo-1/pull-requests/247")

    assert response.status_code == 200

    body = response.json()

    assert body["baseSha"] == "a1b2c3d4e5f6789012345678901234567890abcd"
    assert body["headSha"] == "f1e2d3c4b5a697889012345678901234567890ab"

    paths = [file["path"] for file in body["changedFiles"]]

    assert "src/review_engine.py" in paths


def test_get_pull_request_by_id(client):
    response = client.get("/api/pull-requests/pr-2")

    assert response.status_code == 200
    assert response.json()["number"] == 89


def test_mock_adapter_fault_injection_rate_limit(app_factory):
    from app.services.github.base import GitHubRateLimitedError
    from app.services.github.mock import MockFaultConfig, MockGitHubAdapter

    adapter = MockGitHubAdapter(MockFaultConfig(rate_limited=True))

    with pytest.raises(GitHubRateLimitedError) as exc_info:
        list(adapter.list_repositories())

    assert exc_info.value.retry_after == 30


def test_mock_adapter_missing_files_fault(app_factory):
    from app.services.github.mock import MockFaultConfig, MockGitHubAdapter

    adapter = MockGitHubAdapter(MockFaultConfig(missing_files=True))

    assert list(
        adapter.list_pull_request_files("acme/codesentry-core", 247)
    ) == []


def test_real_github_app_adapter_requires_configuration(app_factory, monkeypatch):
    """The real adapter must fail loudly when App credentials are missing."""

    from app.core.config import get_settings, refresh_settings_cache

    app_factory()

    # Use a temporary environment override so the test does not pick up the
    # real App ID from the developer's local .env file.
    with monkeypatch.context() as environment:
        environment.setenv("GITHUB_ADAPTER", "github-app")
        environment.setenv("GITHUB_APP_ID", "")
        refresh_settings_cache()

        with pytest.raises(RuntimeError, match="GITHUB_APP_ID"):
            get_settings().require_real_mode_ready()

    # Rebuild the cache after monkeypatch restores the original environment.
    refresh_settings_cache()


def test_revision_download_fails_when_not_implemented():
    from app.services.github.base import GitHubAdapter, GitHubError

    adapter = GitHubAdapter()

    with pytest.raises(GitHubError, match="not implemented"):
        adapter.download_revision_archive(
            "example/repository",
            "0123456789abcdef0123456789abcdef01234567",
        )

def test_real_adapter_does_not_automatically_grant_repository_access(client):
    from app.db.session import session_scope
    from app.models.user import User
    from app.services.github.base import GitHubRepositoryData
    from app.services.repositories import RepositoryService

    class FakeRealGitHub:
        is_mock = False

        def list_repositories(self):
            return iter(
                [
                    GitHubRepositoryData(
                        id="gh-999990",
                        github_repo_id=999990,
                        owner="example",
                        name="private-repo",
                        full_name="example/private-repo",
                        description=None,
                        visibility="private",
                        default_branch="main",
                        url="https://github.com/example/private-repo",
                        installation_id=123,
                        is_mock=False,
                    )
                ]
            )

    container = client.app.state.container

    with session_scope(container.session_factory) as db:
        # The second seeded demo user starts with no repository grants.
        user = db.get(User, "user-other")
        assert user is not None

        service = RepositoryService(db, FakeRealGitHub())

        synced = service.sync_repositories(user)

        # The record may be synchronized internally, but it must not be
        # returned or made visible without access.
        assert synced == []
        assert service.list_repositories(user) == []