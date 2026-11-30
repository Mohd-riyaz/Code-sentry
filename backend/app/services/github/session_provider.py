"""GitHub session identity provider.

This provider is not enabled until the login and callback routes are ready.
"""

from __future__ import annotations

import redis
from fastapi import Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ServiceUnavailableError, UnauthorizedError
from app.core.security import AuthContext
from app.services.github.session_auth import authenticate_github_session
from app.services.github.user_sessions import GitHubSessionStore


SESSION_COOKIE_NAME = "codesentry_session"


class GitHubSessionIdentityProvider:
    """Authenticate a browser session and attach current repository access."""

    def authenticate(
        self,
        request: Request,
        settings: Settings,
        db: Session,
    ) -> AuthContext:
        # Never retain a previous authentication context after an error.
        db.info.pop("github_user_access", None)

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

            verified = authenticate_github_session(
                db,
                session_id,
                store,
            )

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

        # This context belongs to the current DB session and user only.
        db.info["github_user_access"] = {
            "user_id": verified.user.id,
            "repository_ids": verified.visible_repository_ids,
        }

        return AuthContext(
            user=verified.user,
            mode="github-session",
            is_demo=False,
        )