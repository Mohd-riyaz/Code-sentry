"""Authenticate a GitHub user session and retrieve current repository access."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.errors import ServiceUnavailableError, UnauthorizedError
from app.models.user import User
from app.services.github.user_access import (
    GitHubUserAccessError,
    get_user_visible_repository_ids,
)
from app.services.github.user_identity import (
    GitHubIdentityError,
    get_github_user_identity,
)
from app.services.github.user_lookup import get_provisioned_github_user
from app.services.github.user_sessions import GitHubSessionStore


@dataclass(frozen=True)
class VerifiedUserSession:
    user: User
    visible_repository_ids: frozenset[int]


def authenticate_github_session(
    db: Session,
    session_id: str,
    session_store: GitHubSessionStore,
) -> VerifiedUserSession:
    """Validate a session and retrieve the user's current GitHub access."""
    session = session_store.get(session_id)

    if session is None:
        raise UnauthorizedError("GitHub session is invalid or expired.")

    try:
        identity = get_github_user_identity(session.access_token)
    except GitHubIdentityError:
        raise UnauthorizedError(
            "GitHub session could not be verified. Please sign in again."
        ) from None

    # A stored session must still correspond to the same GitHub identity.
    if identity.github_user_id != session.github_user_id:
        raise UnauthorizedError(
            "GitHub session does not match the authenticated user."
        )

    user = get_provisioned_github_user(db, identity.github_user_id)

    try:
        repository_ids = get_user_visible_repository_ids(
            session.access_token
        )
    except GitHubUserAccessError:
        # Do not treat a failed access check as an empty or complete list.
        raise ServiceUnavailableError(
            "Could not verify GitHub repository access. Please try again."
        ) from None

    return VerifiedUserSession(
        user=user,
        visible_repository_ids=frozenset(repository_ids),
    )