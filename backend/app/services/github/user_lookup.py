"""Map verified GitHub identities to CodeSentry users."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import UnauthorizedError
from app.models.user import User
from app.services.github.user_identity import GitHubUserIdentity


def get_provisioned_github_user(
    db: Session,
    github_user_id: int,
) -> User:
    """Return an existing non-demo user with the verified GitHub ID."""
    if (
        isinstance(github_user_id, bool)
        or not isinstance(github_user_id, int)
        or github_user_id <= 0
    ):
        raise UnauthorizedError(
            "This GitHub account is not authorized for CodeSentry."
        )

    user = db.scalar(
        select(User).where(User.github_user_id == github_user_id)
    )

    if user is None or user.is_demo_user:
        raise UnauthorizedError(
            "This GitHub account is not authorized for CodeSentry."
        )

    return user


def get_or_create_github_user(
    db: Session,
    identity: GitHubUserIdentity,
) -> User:
    """Find or create a local user for a verified GitHub identity.

    Call this only after verifying the GitHub access token. The placeholder
    email is an internal identifier, not a verified contact address.
    """
    github_id = identity.github_user_id

    if (
        isinstance(github_id, bool)
        or not isinstance(github_id, int)
        or not 0 < github_id <= 9223372036854775807
    ):
        raise UnauthorizedError(
            "This GitHub account is not authorized for CodeSentry."
        )

    existing = db.scalar(
        select(User).where(User.github_user_id == github_id)
    )

    if existing is not None:
        if existing.is_demo_user:
            raise UnauthorizedError(
                "This GitHub account is not authorized for CodeSentry."
            )

        return existing

    login = identity.login.strip()

    if not login or len(login) > 200:
        raise UnauthorizedError("Invalid GitHub identity.")

    display_name = (identity.display_name or login).strip()[:200] or login

    user = User(
        id=f"github-{github_id}",
        email=f"github-{github_id}@example.invalid",
        display_name=display_name,
        github_login=login,
        github_user_id=github_id,
        is_demo_user=False,
    )

    try:
        # A savepoint keeps a conflicting insert from invalidating the
        # surrounding transaction.
        with db.begin_nested():
            db.add(user)
            db.flush()
    except IntegrityError:
        # Concurrent logins may race. Reuse only an account matched by the
        # verified numeric ID, never by login or email alone.
        existing = db.scalar(
            select(User).where(User.github_user_id == github_id)
        )

        if existing is not None and not existing.is_demo_user:
            return existing

        raise UnauthorizedError(
            "This GitHub account could not be provisioned."
        ) from None

    return user