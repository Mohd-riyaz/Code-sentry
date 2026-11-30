"""Encrypted, expiring GitHub user sessions stored in Redis.

This module does not set browser cookies or enable authentication routes.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from dataclasses import dataclass, field

from cryptography.fernet import Fernet, InvalidToken
from redis import Redis

from app.services.github.oauth_exchange import GitHubUserToken


SESSION_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")
MAX_SESSION_SECONDS = 3600


@dataclass(frozen=True)
class GitHubUserSession:
    github_user_id: int
    access_token: str = field(repr=False)


class GitHubSessionStore:
    """Store encrypted user tokens behind random opaque session IDs."""

    def __init__(self, redis_client: Redis, encryption_key: str) -> None:
        self.redis = redis_client

        try:
            self.fernet = Fernet(encryption_key.encode("ascii"))
        except (ValueError, UnicodeError) as exc:
            raise ValueError("Invalid session encryption key.") from exc

    @staticmethod
    def _key(session_id: str) -> str:
        digest = hashlib.sha256(session_id.encode("ascii")).hexdigest()
        return f"codesentry:user-session:{digest}"

    def create(
        self,
        github_user_id: int,
        token: GitHubUserToken,
    ) -> str:
        """Create a session and return its opaque browser-facing ID."""
        if (
            isinstance(github_user_id, bool)
            or not isinstance(github_user_id, int)
            or github_user_id <= 0
        ):
            raise ValueError("A valid GitHub user ID is required.")

        if not token.access_token:
            raise ValueError("A GitHub access token is required.")

        if token.expires_in is None:
            ttl = MAX_SESSION_SECONDS
        else:
            ttl = min(token.expires_in, MAX_SESSION_SECONDS)

        if ttl <= 0:
            raise ValueError("Cannot create a session for an expired token.")

        session_id = secrets.token_urlsafe(32)

        payload = json.dumps(
            {
                "github_user_id": github_user_id,
                "access_token": token.access_token,
            },
            separators=(",", ":"),
        ).encode("utf-8")

        encrypted = self.fernet.encrypt(payload)

        stored = self.redis.set(
            self._key(session_id),
            encrypted,
            ex=ttl,
            nx=True,
        )

        if not stored:
            raise RuntimeError("Could not create the user session.")

        return session_id

    def get(self, session_id: str) -> GitHubUserSession | None:
        """Read a valid session, or return None if it is unavailable."""
        if not SESSION_TOKEN_PATTERN.fullmatch(session_id):
            return None

        encrypted = self.redis.get(self._key(session_id))

        if encrypted is None:
            return None

        try:
            if isinstance(encrypted, str):
                encrypted = encrypted.encode("ascii")

            payload = json.loads(
                self.fernet.decrypt(encrypted).decode("utf-8")
            )

            user_id = payload["github_user_id"]
            access_token = payload["access_token"]

            if (
                isinstance(user_id, bool)
                or not isinstance(user_id, int)
                or user_id <= 0
                or not isinstance(access_token, str)
                or not access_token
            ):
                return None

            return GitHubUserSession(
                github_user_id=user_id,
                access_token=access_token,
            )

        except (
            InvalidToken,
            UnicodeError,
            ValueError,
            TypeError,
            KeyError,
        ):
            return None

    def revoke(self, session_id: str) -> None:
        """Delete a session if the identifier is valid."""
        if SESSION_TOKEN_PATTERN.fullmatch(session_id):
            self.redis.delete(self._key(session_id))