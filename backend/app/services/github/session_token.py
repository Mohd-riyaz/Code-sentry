"""Retrieve a GitHub user token from the current local session."""

from __future__ import annotations

import redis
from fastapi import Request

from app.core.errors import ServiceUnavailableError, UnauthorizedError
from app.models.user import User
from app.services.github.session_provider import SESSION_COOKIE_NAME
from app.services.github.user_sessions import GitHubSessionStore


def get_session_access_token(request: Request, user: User) -> str:
    """Return the token only for the already-authenticated GitHub user."""
    settings = request.app.state.settings

    if settings.auth_mode != "github-session" or user.is_demo_user:
        raise UnauthorizedError(
            "A GitHub user session is required."
        )

    session_id = request.cookies.get(SESSION_COOKIE_NAME)

    if not session_id:
        raise UnauthorizedError("GitHub session is missing.")

    if not settings.session_encryption_key:
        raise ServiceUnavailableError(
            "GitHub session storage is not configured."
        )

    client = None

    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=5,
            socket_timeout=5,
        )

        store = GitHubSessionStore(
            client,
            settings.session_encryption_key,
        )
        session = store.get(session_id)

    except redis.exceptions.RedisError:
        raise ServiceUnavailableError(
            "GitHub session storage is unavailable."
        ) from None

    except ValueError:
        raise ServiceUnavailableError(
            "GitHub session storage is not configured correctly."
        ) from None

    finally:
        if client is not None:
            client.close()

    if (
        session is None
        or user.github_user_id is None
        or session.github_user_id != user.github_user_id
    ):
        raise UnauthorizedError(
            "GitHub session is invalid or does not match the user."
        )

    return session.access_token