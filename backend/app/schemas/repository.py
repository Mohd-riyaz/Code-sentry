"""Repository, pull request, and diff-context schemas (frontend `Repository`, `PullRequest`)."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.base import APIModel


class RepositoryOut(APIModel):
    id: str
    name: str
    full_name: str
    owner: str
    description: str | None = None
    visibility: str
    default_branch: str
    url: str
    created_at: datetime
    updated_at: datetime
    is_mock: bool = False
    installation_id: int | None = None


class PullRequestOut(APIModel):
    id: str
    number: int
    title: str
    description: str | None = None
    base_branch: str
    head_branch: str
    base_sha: str
    head_sha: str
    author: str
    author_avatar: str
    state: str
    draft: bool
    url: str
    created_at: datetime
    updated_at: datetime
    repository_id: str
    repository: RepositoryOut | None = None
    is_mock: bool = False


class ChangedFileOut(APIModel):
    """A file changed by a pull request, with diff context when available."""

    path: str
    change_type: str
    additions: int = 0
    deletions: int = 0
    language: str | None = None
    patch: str | None = None
    blob_sha: str | None = None


class PullRequestDetailOut(PullRequestOut):
    changed_files: list[ChangedFileOut] = Field(default_factory=list)
