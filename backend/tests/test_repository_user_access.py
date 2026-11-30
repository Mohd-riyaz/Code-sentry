"""Tests for request-scoped GitHub repository authorization."""

from __future__ import annotations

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
                    id="gh-100",
                    github_repo_id=100,
                    owner="example",
                    name="repo-one",
                    full_name="example/repo-one",
                    description=None,
                    visibility="private",
                    default_branch="main",
                    url="https://github.com/example/repo-one",
                    installation_id=1,
                    is_mock=False,
                ),
                GitHubRepositoryData(
                    id="gh-200",
                    github_repo_id=200,
                    owner="example",
                    name="repo-two",
                    full_name="example/repo-two",
                    description=None,
                    visibility="private",
                    default_branch="main",
                    url="https://github.com/example/repo-two",
                    installation_id=1,
                    is_mock=False,
                ),
            ]
        )


def add_user(db, user_id):
    user = User(
        id=user_id,
        email=f"{user_id}@example.invalid",
        display_name=user_id,
        is_demo_user=False,
    )
    db.add(user)
    db.flush()
    return user


def test_non_demo_user_fails_closed_without_access_context(client):
    container = client.app.state.container

    with session_scope(container.session_factory) as db:
        user = add_user(db, "github-user-one")
        service = RepositoryService(db, FakeRealGitHub())

        assert service.sync_repositories(user) == []
        assert service.accessible_repository_ids(user) == set()
        assert service.list_repositories(user) == []


def test_users_only_see_their_current_github_repositories(client):
    container = client.app.state.container

    with session_scope(container.session_factory) as db:
        first = add_user(db, "github-user-one")
        second = add_user(db, "github-user-two")
        service = RepositoryService(db, FakeRealGitHub())

        # First user can see only GitHub repository 100.
        db.info["github_user_access"] = {
            "user_id": first.id,
            "repository_ids": frozenset({100}),
        }

        synced = service.sync_repositories(first)

        assert [repo.full_name for repo in synced] == ["example/repo-one"]
        assert [
            repo.full_name for repo in service.list_repositories(first)
        ] == ["example/repo-one"]

        # The first user's context must not authorize a different user.
        assert service.list_repositories(second) == []

        # Second user can see only GitHub repository 200.
        db.info["github_user_access"] = {
            "user_id": second.id,
            "repository_ids": frozenset({200}),
        }

        assert [
            repo.full_name for repo in service.list_repositories(second)
        ] == ["example/repo-two"]

        # A fresh empty access list removes visibility immediately.
        db.info["github_user_access"] = {
            "user_id": second.id,
            "repository_ids": frozenset(),
        }

        assert service.list_repositories(second) == []