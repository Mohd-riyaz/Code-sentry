"""GitHub adapter interface, data objects, and error taxonomy.

Implementations:
* mock — synthetic demo data.
* github-app — read-only GitHub App integration.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

from app.core.errors import (
    NotFoundError,
    UpstreamError,
    UpstreamRateLimitedError,
    UpstreamTimeoutError,
)


@dataclass(frozen=True)
class GitHubRepositoryData:
    id: str
    github_repo_id: int | None
    owner: str
    name: str
    full_name: str
    description: str | None
    visibility: str
    default_branch: str
    url: str
    installation_id: int | None
    is_mock: bool


@dataclass(frozen=True)
class GitHubPullRequestData:
    id: str
    number: int
    title: str
    description: str | None
    base_branch: str
    head_branch: str
    base_sha: str
    head_sha: str
    author: str
    author_avatar: str
    state: str
    draft: bool
    url: str
    created_at: datetime | None
    updated_at: datetime | None
    is_mock: bool


@dataclass(frozen=True)
class GitHubChangedFileData:
    path: str
    change_type: str
    additions: int
    deletions: int
    patch: str | None
    blob_sha: str | None


@dataclass(frozen=True)
class GitHubFileContentData:
    path: str
    content: str
    encoding: str
    size_bytes: int
    truncated: bool
    blob_sha: str | None


class GitHubError(UpstreamError):
    code = "github_error"
    status_code = 502


class GitHubNotFoundError(GitHubError, NotFoundError):
    """A requested repository, pull request, or file was not found."""

    status_code = 404
    code = "github_not_found"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        NotFoundError.__init__(
            self,
            message,
            code=self.code,
            details=details,
        )


class GitHubPermissionError(GitHubError):
    status_code = 403
    code = "github_permission_denied"


class GitHubRateLimitedError(GitHubError, UpstreamRateLimitedError):
    status_code = 429
    code = "github_rate_limited"

    def __init__(
        self, message: str, *, retry_after: int | None = None
    ) -> None:
        details = {"retry_after_seconds": retry_after} if retry_after else {}

        UpstreamRateLimitedError.__init__(
            self,
            message,
            code=self.code,
            status_code=self.status_code,
            details=details,
        )

        self.retry_after = retry_after


class GitHubTimeoutError(GitHubError, UpstreamTimeoutError):
    status_code = 504
    code = "github_timeout"


class GitHubAdapter:
    """Read-only GitHub access interface."""

    is_mock: bool = False

    def list_repositories(
        self, *, page_size: int = 50
    ) -> Iterator[GitHubRepositoryData]:
        raise NotImplementedError

    def get_repository(self, full_name: str) -> GitHubRepositoryData:
        raise NotImplementedError

    def list_pull_requests(
        self, full_name: str, *, page_size: int = 50
    ) -> Iterator[GitHubPullRequestData]:
        raise NotImplementedError
    def list_revision_files(
        self,
        full_name: str,
        base_sha: str,
        head_sha: str,
    ) -> list[GitHubChangedFileData]:
        """Return changed files for two recorded commit SHAs."""
        raise GitHubError(
            "Revision comparison is not implemented for this adapter."
        )
    def get_pull_request(
        self, full_name: str, number: int
    ) -> GitHubPullRequestData:
        raise NotImplementedError

    def list_pull_request_files(
        self, full_name: str, number: int
    ) -> Iterator[GitHubChangedFileData]:
        raise NotImplementedError

    def get_file_content(
        self, full_name: str, path: str, ref: str
    ) -> GitHubFileContentData:
        raise NotImplementedError

    def download_revision_archive(
        self, full_name: str, commit_sha: str
    ) -> bytes:
        """Return an archive for an exact repository commit.

        This fallback fails safely until an adapter implements the download.
        The caller must validate and safely extract the returned archive.
        """
        raise GitHubError(
            "Complete revision download is not implemented for this adapter."
        )

    def check_access(self, full_name: str) -> bool:
        raise NotImplementedError


@dataclass
class MockFaultConfig:
    """Fault injection for mock adapter tests."""

    fail_repositories: bool = False
    fail_pull_requests: bool = False
    rate_limited: bool = False
    timeout: bool = False
    missing_files: bool = False


__all__ = [
    "GitHubAdapter",
    "GitHubRepositoryData",
    "GitHubPullRequestData",
    "GitHubChangedFileData",
    "GitHubFileContentData",
    "GitHubError",
    "GitHubNotFoundError",
    "GitHubRateLimitedError",
    "GitHubTimeoutError",
    "GitHubPermissionError",
    "MockFaultConfig",
]