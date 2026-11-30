"""Synchronize repository records.

Repository records may be stored without granting a user access.
Access is granted only when explicitly requested by the caller.

User-specific GitHub authorization is not yet connected.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.repository import PullRequest, Repository, RepositoryAccess
from app.models.user import User
from app.services.github.base import (
    GitHubAdapter,
    GitHubError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubPullRequestData,
    GitHubRateLimitedError,
    GitHubRepositoryData,
)


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:20]}"


class RepositoryService:
    def __init__(self, db: Session, github: GitHubAdapter) -> None:
        self.db = db
        self.github = github

    # --- authorization -----------------------------------------------------
    def accessible_repository_ids(self, user: User) -> set[str]:
        """Return repository IDs authorized for this request.

        Demo users continue to use explicit local grants.

        Non-demo users require a verified GitHub access context in the current
        database session. Missing or mismatched context fails closed.
        """
        if user.is_demo_user:
            rows = self.db.scalars(
                select(RepositoryAccess.repository_id).where(
                    RepositoryAccess.user_id == user.id
                )
            ).all()
            return set(rows)

        access_context = self.db.info.get("github_user_access")

        if not isinstance(access_context, dict):
            return set()

        if access_context.get("user_id") != user.id:
            return set()

        visible_github_ids = access_context.get("repository_ids")

        if not isinstance(visible_github_ids, frozenset):
            return set()

        if not visible_github_ids:
            return set()

        rows = self.db.scalars(
            select(Repository.id).where(
                Repository.github_repo_id.in_(visible_github_ids),
                Repository.is_mock.is_(False),
            )
        ).all()

        return set(rows)

    def get_repository_for_user(self, user: User, repository_id: str) -> Repository:
        repository = self.db.get(Repository, repository_id)
        if repository is None or repository.id not in self.accessible_repository_ids(user):
            raise NotFoundError(f"Repository '{repository_id}' not found.")
        return repository

    def list_repositories(self, user: User) -> list[Repository]:
        ids = self.accessible_repository_ids(user)
        if not ids:
            return []
        return list(
            self.db.scalars(select(Repository).where(Repository.id.in_(ids)).order_by(Repository.full_name))
        )

    # --- sync from adapter -------------------------------------------------
    def sync_repositories(self, user: User, *, grant_access: bool = False) -> list[Repository]:
        """Pull the adapter's repository list and upsert rows.

        Access is granted only when ``grant_access`` is true (seed/explicit
        setup) or when the real GitHub adapter has already scoped the list to
        the user's installation. The mock adapter lists all synthetic
        repositories, so it must never auto-grant them to every caller.
        """
        synced: list[Repository] = []
        should_grant = grant_access
        try:
            for data in self.github.list_repositories():
                synced.append(self._upsert_repository(data, user, grant_access=should_grant))
        except GitHubError:
            raise
        authorized_ids = self.accessible_repository_ids(user)

        return [
            repository
            for repository in synced
            if repository.id in authorized_ids
        ]

    def _upsert_repository(
        self, data: GitHubRepositoryData, user: User, *, grant_access: bool = True
    ) -> Repository:
        repository = self.db.scalar(select(Repository).where(Repository.full_name == data.full_name))
        if repository is None:
            repository = Repository(
                id=data.id if data.is_mock else new_id("repo"),
                full_name=data.full_name,
            )
            self.db.add(repository)
        repository.github_repo_id = data.github_repo_id
        repository.owner = data.owner
        repository.name = data.name
        repository.description = data.description
        repository.visibility = data.visibility
        repository.default_branch = data.default_branch
        repository.url = data.url
        repository.installation_id = data.installation_id
        repository.is_mock = data.is_mock
        grant = self.db.scalar(
            select(RepositoryAccess).where(
                RepositoryAccess.user_id == user.id,
                RepositoryAccess.repository_id == repository.id,
            )
        )
        if grant is None and grant_access:
            self.db.add(
                RepositoryAccess(
                    id=new_id("access"),
                    user_id=user.id,
                    repository_id=repository.id,
                    permission="read",
                )
            )
        self.db.flush()
        return repository

    # --- pull requests -----------------------------------------------------
    def sync_pull_requests(self, repository: Repository) -> list[PullRequest]:
        try:
            for data in self.github.list_pull_requests(repository.full_name):
                self._upsert_pull_request(repository, data)
        except GitHubError:
            raise
        return list(
            self.db.scalars(
                select(PullRequest)
                .where(PullRequest.repository_id == repository.id)
                .order_by(PullRequest.number.desc())
            )
        )

    def _upsert_pull_request(self, repository: Repository, data: GitHubPullRequestData) -> PullRequest:
        pr = self.db.scalar(
            select(PullRequest).where(
                PullRequest.repository_id == repository.id,
                PullRequest.number == data.number,
            )
        )
        if pr is None:
            pr = PullRequest(
                id=data.id if data.is_mock else new_id("pr"),
                repository_id=repository.id,
                number=data.number,
            )
            self.db.add(pr)
        pr.title = data.title
        pr.description = data.description
        pr.base_branch = data.base_branch
        pr.head_branch = data.head_branch
        pr.base_sha = data.base_sha
        pr.head_sha = data.head_sha
        pr.author = data.author
        pr.author_avatar = data.author_avatar
        pr.state = data.state
        pr.draft = data.draft
        pr.url = data.url
        pr.github_created_at = data.created_at
        pr.github_updated_at = data.updated_at
        pr.is_mock = data.is_mock
        self.db.flush()
        return pr

    def get_pull_request_for_user(self, user: User, pull_request_id: str) -> tuple[Repository, PullRequest]:
        pr = self.db.get(PullRequest, pull_request_id)
        if pr is None:
            raise NotFoundError(f"Pull request '{pull_request_id}' not found.")
        repository = self.get_repository_for_user(user, pr.repository_id)
        return repository, pr

    def list_pull_requests(self, user: User, repository_id: str) -> list[PullRequest]:
        repository = self.get_repository_for_user(user, repository_id)
        return list(
            self.db.scalars(
                select(PullRequest)
                .where(PullRequest.repository_id == repository.id)
                .order_by(PullRequest.number.desc())
            )
        )

    def get_pull_request_by_number(
        self, user: User, repository_id: str, number: int
    ) -> tuple[Repository, PullRequest]:
        repository = self.get_repository_for_user(user, repository_id)
        pr = self.db.scalar(
            select(PullRequest).where(
                PullRequest.repository_id == repository.id, PullRequest.number == number
            )
        )
        if pr is None:
            raise NotFoundError(f"Pull request #{number} not found in repository '{repository.full_name}'.")
        return repository, pr

    def count_pull_requests(self, repository_id: str) -> int:
        return int(
            self.db.scalar(
                select(func.count())
                .select_from(PullRequest)
                .where(PullRequest.repository_id == repository_id)
            )
            or 0
        )


__all__ = [
    "RepositoryService",
    "new_id",
    "GitHubError",
    "GitHubPermissionError",
    "GitHubRateLimitedError",
    "GitHubNotFoundError",
]
