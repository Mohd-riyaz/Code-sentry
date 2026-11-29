"""Mock GitHub adapter behavior: repositories, PRs, files, error handling."""

from __future__ import annotations


def test_list_repositories_returns_seeded_mock_data(client):
    response = client.get("/api/repositories")
    assert response.status_code == 200
    repos = response.json()
    assert len(repos) == 4
    assert all(r["isMock"] for r in repos)
    assert {r["id"] for r in repos} == {"repo-1", "repo-2", "repo-3", "repo-4"}
    assert response.headers["X-Total-Count"] == "4"


def test_repository_pagination(client):
    response = client.get("/api/repositories", params={"limit": 2, "offset": 1})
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
    prs = response.json()
    assert [pr["number"] for pr in prs] == [247, 245]  # newest first
    assert all(pr["repositoryId"] == "repo-1" for pr in prs)


def test_pull_request_detail_includes_changed_files(client):
    response = client.get("/api/repositories/repo-1/pull-requests/247")
    assert response.status_code == 200
    body = response.json()
    assert body["baseSha"] == "a1b2c3d4e5f6789012345678901234567890abcd"
    assert body["headSha"] == "f1e2d3c4b5a697889012345678901234567890ab"
    paths = [f["path"] for f in body["changedFiles"]]
    assert "src/review_engine.py" in paths


def test_get_pull_request_by_id(client):
    response = client.get("/api/pull-requests/pr-2")
    assert response.status_code == 200
    assert response.json()["number"] == 89


def test_mock_adapter_fault_injection_rate_limit(app_factory):
    from app.services.github.base import GitHubRateLimitedError
    from app.services.github.mock import MockFaultConfig, MockGitHubAdapter

    adapter = MockGitHubAdapter(MockFaultConfig(rate_limited=True))
    try:
        list(adapter.list_repositories())
        raise AssertionError("expected rate limit error")
    except GitHubRateLimitedError as exc:
        assert exc.retry_after == 30


def test_mock_adapter_missing_files_fault(app_factory):
    from app.services.github.mock import MockFaultConfig, MockGitHubAdapter

    adapter = MockGitHubAdapter(MockFaultConfig(missing_files=True))
    assert list(adapter.list_pull_request_files("acme/codesentry-core", 247)) == []


def test_real_github_app_adapter_requires_configuration(app_factory):
    """Selecting the real adapter without credentials must fail loudly, not silently mock."""

    from app.core.config import refresh_settings_cache

    app_factory()  # ensure base env is set up
    import os

    os.environ["GITHUB_ADAPTER"] = "github-app"
    os.environ.pop("GITHUB_APP_ID", None)
    refresh_settings_cache()
    from app.core.config import get_settings

    try:
        get_settings().require_real_mode_ready()
        raise AssertionError("expected RuntimeError for missing GitHub App config")
    except RuntimeError as exc:
        assert "GITHUB_APP_ID" in str(exc)
    finally:
        os.environ.pop("GITHUB_ADAPTER", None)
        refresh_settings_cache()
