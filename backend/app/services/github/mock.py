"""Mock GitHub adapter.

Synthetic demo data mirroring the frontend demo dataset (repo-1..4, PRs).
NO network access, NO real GitHub data. Every record is flagged ``is_mock``
so the UI/API can label it clearly. Supports fault injection for testing
error handling (rate limits, timeouts, missing files).
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from datetime import UTC, datetime

from app.core.errors import NotFoundError
from app.services.github.base import (
    GitHubAdapter,
    GitHubChangedFileData,
    GitHubFileContentData,
    GitHubNotFoundError,
    GitHubPullRequestData,
    GitHubRepositoryData,
    MockFaultConfig,
)


def _dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def _stable_id(prefix: str, *parts: object) -> str:
    digest = hashlib.sha1("|".join(str(p) for p in parts)).hexdigest()[:12]
    return f"{prefix}-{digest}"


MOCK_REPOSITORIES: list[dict] = [
    {
        "id": "repo-1",
        "github_repo_id": 90001,
        "owner": "acme",
        "name": "codesentry-core",
        "description": "Core engine for AI-assisted code review and repair",
        "visibility": "private",
        "default_branch": "main",
    },
    {
        "id": "repo-2",
        "github_repo_id": 90002,
        "owner": "acme",
        "name": "payment-service",
        "description": "Payment processing microservice with Stripe integration",
        "visibility": "private",
        "default_branch": "main",
    },
    {
        "id": "repo-3",
        "github_repo_id": 90003,
        "owner": "acme",
        "name": "user-dashboard",
        "description": "React-based user dashboard with real-time analytics",
        "visibility": "public",
        "default_branch": "main",
    },
    {
        "id": "repo-4",
        "github_repo_id": 90004,
        "owner": "acme",
        "name": "api-gateway",
        "description": "GraphQL federation gateway with rate limiting",
        "visibility": "private",
        "default_branch": "main",
    },
]

MOCK_PULL_REQUESTS: list[dict] = [
    {
        "id": "pr-1",
        "repository_id": "repo-1",
        "number": 247,
        "title": "Add support for TypeScript 5.7 strict mode",
        "description": (
            "This PR updates the TypeScript configuration to enable strict mode features introduced "
            "in TS 5.7, including stricter null checks and improved inference for generics."
        ),
        "base_branch": "main",
        "head_branch": "feat/ts-57-strict",
        "base_sha": "a1b2c3d4e5f6789012345678901234567890abcd",
        "head_sha": "f1e2d3c4b5a697889012345678901234567890ab",
        "author": "sarah-chen",
        "author_avatar": "https://github.com/sarah-chen.png",
        "state": "open",
        "draft": False,
        "created_at": "2025-11-20T14:00:00Z",
        "updated_at": "2025-11-25T10:30:00Z",
    },
    {
        "id": "pr-2",
        "repository_id": "repo-2",
        "number": 89,
        "title": "Refactor payment retry logic with exponential backoff",
        "description": (
            "Replace the fixed-interval retry with exponential backoff and jitter. Adds circuit "
            "breaker pattern to prevent cascade failures."
        ),
        "base_branch": "main",
        "head_branch": "refactor/payment-retry",
        "base_sha": "b2c3d4e5f6789012345678901234567890abcde1",
        "head_sha": "e2d3c4b5a697889012345678901234567890abc1",
        "author": "marcus-johnson",
        "author_avatar": "https://github.com/marcus-johnson.png",
        "state": "open",
        "draft": False,
        "created_at": "2025-11-22T09:00:00Z",
        "updated_at": "2025-11-26T15:20:00Z",
    },
    {
        "id": "pr-3",
        "repository_id": "repo-3",
        "number": 156,
        "title": "Implement dark mode persistence across sessions",
        "description": (
            "Store theme preference in localStorage and sync with system preference. Fixes hydration "
            "mismatch on initial load."
        ),
        "base_branch": "main",
        "head_branch": "feat/dark-mode-persistence",
        "base_sha": "c3d4e5f6789012345678901234567890abcdef12",
        "head_sha": "d3c4b5a697889012345678901234567890abcdef2",
        "author": "alex-kumar",
        "author_avatar": "https://github.com/alex-kumar.png",
        "state": "open",
        "draft": False,
        "created_at": "2025-11-24T11:00:00Z",
        "updated_at": "2025-11-27T13:45:00Z",
    },
    {
        "id": "pr-4",
        "repository_id": "repo-4",
        "number": 312,
        "title": "Add request validation middleware for GraphQL queries",
        "description": (
            "Implement depth and complexity limiting for incoming GraphQL queries. Includes "
            "configurable thresholds per operation type."
        ),
        "base_branch": "main",
        "head_branch": "feat/graphql-validation",
        "base_sha": "d4e5f6789012345678901234567890abcdef1234",
        "head_sha": "c4b5a697889012345678901234567890abcdef123",
        "author": "priya-sharma",
        "author_avatar": "https://github.com/priya-sharma.png",
        "state": "open",
        "draft": True,
        "created_at": "2025-11-26T10:00:00Z",
        "updated_at": "2025-11-28T14:20:00Z",
    },
    {
        "id": "pr-5",
        "repository_id": "repo-1",
        "number": 245,
        "title": "Fix memory leak in WebSocket connection handler",
        "description": (
            "Connection cleanup was not being called on abnormal disconnect. Added proper cleanup in "
            "finally block and connection registry."
        ),
        "base_branch": "main",
        "head_branch": "fix/websocket-memory-leak",
        "base_sha": "e5f6789012345678901234567890abcdef123456",
        "head_sha": "b5a697889012345678901234567890abcdef12345",
        "author": "sarah-chen",
        "author_avatar": "https://github.com/sarah-chen.png",
        "state": "open",
        "draft": False,
        "created_at": "2025-11-18T16:00:00Z",
        "updated_at": "2025-11-24T09:15:00Z",
    },
]

# Python files with deliberate, Ruff-detectable issues — used to exercise the
# real Ruff analyzer against mock repositories (clearly labeled demo content).
PYTHON_SOURCES: dict[str, dict[str, str]] = {
    "repo-1": {
        "src/review_engine.py": '''"""Review engine helpers (demo content)."""

import os
import json


def process_review(review_id):
    print("Processing review", review_id)  # noqa: F401 demo finding
    data = eval(json.loads(os.environ.get("REVIEW_DATA", "{}")))  # demo
    return data


def load_state(path):
    f = open(path)
    try:
        return f.read()
    except Exception:
        pass
    finally:
        f.close()


def unused_helper():
    x = 10
    return json
''',
        "src/config.py": '''"""Configuration demo content."""

API_KEY = "sk-live_abcdef1234567890"


def get_timeout():
    return 30
''',
    },
    "repo-2": {
        "payment/processor.py": '''"""Payment processor demo content."""

import requests


def charge(card, amount):
    if amount == None:
        raise ValueError("amount required")
    response = requests.post("https://payments.example/charge", data={"card": card})
    return response
''',
    },
    "repo-3": {},
    "repo-4": {},
}


def _changed_files_for(pr: dict) -> list[dict]:
    repo_id = pr["repository_id"]
    sources = PYTHON_SOURCES.get(repo_id, {})
    files: list[dict] = []
    for path, content in sources.items():
        files.append(
            {
                "path": path,
                "change_type": "modified",
                "additions": 12,
                "deletions": 4,
                "patch": None,
                "blob_sha": hashlib.sha1(content.encode()).hexdigest(),
            }
        )
    if repo_id == "repo-1":
        files.append(
            {
                "path": "README.md",
                "change_type": "modified",
                "additions": 3,
                "deletions": 1,
                "patch": None,
                "blob_sha": None,
            }
        )
    return files


class MockGitHubAdapter(GitHubAdapter):
    """Synthetic GitHub data. Clearly labeled mock — never real repository data."""

    is_mock = True

    def __init__(self, faults: MockFaultConfig | None = None) -> None:
        self.faults = faults or MockFaultConfig()
    
    def list_revision_files(
        self,
        full_name: str,
        base_sha: str,
        head_sha: str,
    ) -> list[GitHubChangedFileData]:
        """Return synthetic files for a matching seeded PR revision."""
        self._guard(prs=True)
        repo = self._repo(full_name)

        matches = [
            pr
            for pr in MOCK_PULL_REQUESTS
            if pr["repository_id"] == repo["id"]
            and pr["base_sha"] == base_sha
            and pr["head_sha"] == head_sha
        ]

        if len(matches) != 1:
            raise GitHubNotFoundError(
                "No unique mock pull request matches the recorded revisions."
            )

        if self.faults.missing_files:
            return []

        return [
            GitHubChangedFileData(**file_data)
            for file_data in _changed_files_for(matches[0])
        ]
    def _guard(self, *, prs: bool = False) -> None:
        from app.services.github.base import (
            GitHubRateLimitedError,
            GitHubTimeoutError,
            UpstreamError,
        )

        if self.faults.timeout:
            raise GitHubTimeoutError("Mock GitHub adapter timed out (fault injection).")
        if self.faults.rate_limited:
            raise GitHubRateLimitedError(
                "Mock GitHub API rate limit exceeded (fault injection).", retry_after=30
            )
        if prs and self.faults.fail_pull_requests:
            raise UpstreamError("Mock GitHub adapter failed to list pull requests (fault injection).")
        if not prs and self.faults.fail_repositories:
            raise UpstreamError("Mock GitHub adapter failed to list repositories (fault injection).")

    def _repo(self, full_name: str) -> dict:
        for repo in MOCK_REPOSITORIES:
            if f"{repo['owner']}/{repo['name']}".lower() == full_name.lower():
                return repo
        raise NotFoundError(f"Mock repository '{full_name}' does not exist.")

    def list_repositories(self, *, page_size: int = 50) -> Iterator[GitHubRepositoryData]:
        self._guard()
        for repo in MOCK_REPOSITORIES:
            yield self._to_repo_data(repo)

    def get_repository(self, full_name: str) -> GitHubRepositoryData:
        self._guard()
        return self._to_repo_data(self._repo(full_name))

    def check_access(self, full_name: str) -> bool:
        try:
            self._repo(full_name)
        except NotFoundError:
            return False
        return True

    def list_pull_requests(self, full_name: str, *, page_size: int = 50) -> Iterator[GitHubPullRequestData]:
        self._guard(prs=True)
        repo = self._repo(full_name)
        for pr in MOCK_PULL_REQUESTS:
            if pr["repository_id"] == repo["id"]:
                yield self._to_pr_data(pr)

    def get_pull_request(self, full_name: str, number: int) -> GitHubPullRequestData:
        self._guard(prs=True)
        repo = self._repo(full_name)
        for pr in MOCK_PULL_REQUESTS:
            if pr["repository_id"] == repo["id"] and pr["number"] == number:
                return self._to_pr_data(pr)
        raise NotFoundError(f"Pull request #{number} does not exist in mock repository '{full_name}'.")

    def list_pull_request_files(self, full_name: str, number: int) -> Iterator[GitHubChangedFileData]:
        self._guard(prs=True)
        repo = self._repo(full_name)
        pr = next(
            (p for p in MOCK_PULL_REQUESTS if p["repository_id"] == repo["id"] and p["number"] == number),
            None,
        )
        if pr is None:
            raise NotFoundError(f"Pull request #{number} does not exist in mock repository '{full_name}'.")
        if self.faults.missing_files:
            return
        for f in _changed_files_for(pr):
            yield GitHubChangedFileData(**f)

    def get_file_content(self, full_name: str, path: str, ref: str) -> GitHubFileContentData:
        self._guard()
        repo = self._repo(full_name)
        sources = PYTHON_SOURCES.get(repo["id"], {})
        content = sources.get(path)
        if content is None:
            raise GitHubNotFoundError(
                f"File '{path}' not found at ref '{ref}' in mock repository '{full_name}'."
            )
        return GitHubFileContentData(
            path=path,
            content=content,
            encoding="utf-8",
            size_bytes=len(content.encode()),
            truncated=False,
            blob_sha=hashlib.sha1(content.encode()).hexdigest(),
        )

    # --- helpers -----------------------------------------------------------
    def _to_repo_data(self, repo: dict) -> GitHubRepositoryData:
        return GitHubRepositoryData(
            id=repo["id"],
            github_repo_id=repo["github_repo_id"],
            owner=repo["owner"],
            name=repo["name"],
            full_name=f"{repo['owner']}/{repo['name']}",
            description=repo["description"],
            visibility=repo["visibility"],
            default_branch=repo["default_branch"],
            url=f"https://github.com/{repo['owner']}/{repo['name']}",
            installation_id=None,
            is_mock=True,
        )

    def _to_pr_data(self, pr: dict) -> GitHubPullRequestData:
        repo = next(r for r in MOCK_REPOSITORIES if r["id"] == pr["repository_id"])
        full_name = f"{repo['owner']}/{repo['name']}"
        return GitHubPullRequestData(
            id=pr["id"],
            number=pr["number"],
            title=pr["title"],
            description=pr["description"],
            base_branch=pr["base_branch"],
            head_branch=pr["head_branch"],
            base_sha=pr["base_sha"],
            head_sha=pr["head_sha"],
            author=pr["author"],
            author_avatar=pr["author_avatar"],
            state=pr["state"],
            draft=pr["draft"],
            url=f"https://github.com/{full_name}/pull/{pr['number']}",
            created_at=_dt(pr["created_at"]),
            updated_at=_dt(pr["updated_at"]),
            is_mock=True,
        )
