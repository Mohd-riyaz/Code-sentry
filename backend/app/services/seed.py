"""Demo data seeding.

Creates the demo users, repositories, pull requests (from the mock GitHub
adapter), and default check definitions so the project runs without any
external credentials. Every seeded record is clearly flagged as mock data.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.patch import CheckDefinition
from app.models.user import User
from app.services.github.base import GitHubAdapter
from app.services.repositories import RepositoryService

DEMO_USERS = [
    {
        "id": "user-demo",
        "email": "demo@codesentry.local",
        "display_name": "Demo User",
        "github_login": None,
    },
    {
        "id": "user-other",
        "email": "other@codesentry.local",
        "display_name": "Other User",
        "github_login": None,
    },
]

DEFAULT_CHECKS = [
    {
        "id": "check-ruff",
        "name": "Ruff lint",
        "description": "Run Ruff against the patched Python files.",
        "category": "lint",
        "enabled": True,
        "required": True,
        "command": "ruff check .",
        "timeout_seconds": 120,
        "config": {},
    },
    {
        "id": "check-tests",
        "name": "Unit tests",
        "description": "Run the repository's unit test suite.",
        "category": "test",
        "enabled": True,
        "required": True,
        "command": "python -m pytest -x -q",
        "timeout_seconds": 600,
        "config": {},
    },
    {
        "id": "check-build",
        "name": "Build",
        "description": "Verify the project builds successfully.",
        "category": "build",
        "enabled": True,
        "required": False,
        "command": None,
        "timeout_seconds": 300,
        "config": {},
    },
    {
        "id": "check-security",
        "name": "Dependency security scan",
        "description": "Scan dependencies for known vulnerabilities.",
        "category": "security",
        "enabled": True,
        "required": False,
        "command": None,
        "timeout_seconds": 300,
        "config": {},
    },
]


def seed_demo_data(db: Session, github: GitHubAdapter) -> None:
    repositories = RepositoryService(db, github)

    for spec in DEMO_USERS:
        existing = db.scalar(select(User).where(User.id == spec["id"]))
        if existing is None:
            db.add(User(is_demo_user=True, **spec))

    for check in DEFAULT_CHECKS:
        if db.get(CheckDefinition, check["id"]) is None:
            db.add(CheckDefinition(**check))

    demo_user = db.scalar(select(User).where(User.email == DEMO_USERS[0]["email"]))
    assert demo_user is not None
    repositories.sync_repositories(demo_user, grant_access=True)
    for repository in repositories.list_repositories(demo_user):
        repositories.sync_pull_requests(repository)
    db.flush()
