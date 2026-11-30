"""Tests for mapping verified GitHub identities to local users."""

from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import app.models  # noqa: F401 - register database models
from app.core.errors import UnauthorizedError
from app.db.base import Base
from app.models.user import User
from app.services.github.user_lookup import get_provisioned_github_user
from app.services.github.user_identity import GitHubUserIdentity
from app.services.github.user_lookup import get_or_create_github_user

@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


def test_finds_user_by_stable_github_id(db):
    user = User(
        id="user-1",
        email="person@example.invalid",
        display_name="Person",
        github_login="old-login",
        github_user_id=12345,
        is_demo_user=False,
    )
    db.add(user)
    db.commit()

    found = get_provisioned_github_user(db, 12345)

    assert found.id == "user-1"


def test_unknown_github_user_is_rejected(db):
    with pytest.raises(UnauthorizedError):
        get_provisioned_github_user(db, 12345)


def test_demo_user_is_not_accepted_as_github_user(db):
    db.add(
        User(
            id="demo-user",
            email="demo@example.invalid",
            display_name="Demo",
            github_user_id=12345,
            is_demo_user=True,
        )
    )
    db.commit()

    with pytest.raises(UnauthorizedError):
        get_provisioned_github_user(db, 12345)


def test_username_alone_does_not_link_account(db):
    db.add(
        User(
            id="user-1",
            email="person@example.invalid",
            display_name="Person",
            github_login="example-user",
            github_user_id=None,
            is_demo_user=False,
        )
    )
    db.commit()

    with pytest.raises(UnauthorizedError):
        get_provisioned_github_user(db, 12345)


@pytest.mark.parametrize("invalid_id", [0, -1, True])
def test_invalid_github_user_id_is_rejected(db, invalid_id):
    with pytest.raises(UnauthorizedError):
        get_provisioned_github_user(db, invalid_id)

def test_first_login_creates_a_non_demo_user(db):
    identity = GitHubUserIdentity(
        github_user_id=12345,
        login="new-user",
        display_name="New User",
    )

    user = get_or_create_github_user(db, identity)
    db.commit()

    assert user.id == "github-12345"
    assert user.github_user_id == 12345
    assert user.github_login == "new-user"
    assert user.display_name == "New User"
    assert user.email == "github-12345@example.invalid"
    assert user.is_demo_user is False


def test_repeat_login_returns_existing_user_by_github_id(db):
    identity = GitHubUserIdentity(
        github_user_id=12345,
        login="new-user",
        display_name="New User",
    )

    first = get_or_create_github_user(db, identity)
    db.commit()

    # A changed login must not create a second account.
    renamed = GitHubUserIdentity(
        github_user_id=12345,
        login="renamed-user",
        display_name="Renamed User",
    )
    second = get_or_create_github_user(db, renamed)

    assert second.id == first.id
    assert db.query(User).count() == 1


def test_first_login_does_not_link_existing_user_by_login(db):
    db.add(
        User(
            id="existing-user",
            email="existing@example.invalid",
            display_name="Existing User",
            github_login="same-login",
            github_user_id=None,
            is_demo_user=False,
        )
    )
    db.commit()

    identity = GitHubUserIdentity(
        github_user_id=12345,
        login="same-login",
        display_name="Another User",
    )

    with pytest.raises(UnauthorizedError):
        get_or_create_github_user(db, identity)

    existing = db.get(User, "existing-user")
    assert existing.github_user_id is None
    assert db.query(User).count() == 1


def test_first_login_rejects_matching_demo_user(db):
    db.add(
        User(
            id="demo-user",
            email="demo@example.invalid",
            display_name="Demo User",
            github_user_id=12345,
            is_demo_user=True,
        )
    )
    db.commit()

    identity = GitHubUserIdentity(
        github_user_id=12345,
        login="demo-user",
        display_name="Demo User",
    )

    with pytest.raises(UnauthorizedError):
        get_or_create_github_user(db, identity)

    assert db.query(User).count() == 1