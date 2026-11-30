"""Authentication and identity resolution.

Two modes, configured via AUTH_MODE:

* ``demo``   — explicit development/demo mode. A fixed bearer token authenticates
  the seeded demo user; ``X-Demo-User`` may select another seeded user (used by
  tests to exercise authorization boundaries). Clearly labeled, NOT production.
* ``github`` — verifies a GitHub user access token against the GitHub API and
  maps it to a local user. Requires external GitHub App/OAuth setup (see
  README); it is prepared but cannot be fully validated without credentials.

Authorization (which repositories a user may see) is enforced separately in
`app.services.repositories` via the repository_access table.
"""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import UnauthorizedError
from app.models.user import User


@dataclass(frozen=True)
class AuthContext:
    user: User
    mode: str
    is_demo: bool


class IdentityProvider:
    """Resolves a request into a user, or raises UnauthorizedError."""

    def authenticate(
        self, request: Request, settings: Settings, db: Session
    ) -> AuthContext:  # pragma: no cover - interface
        raise NotImplementedError


class DemoIdentityProvider(IdentityProvider):
    """Development/demo authentication. Never use in production."""

    def authenticate(self, request: Request, settings: Settings, db: Session) -> AuthContext:
        header = request.headers.get("authorization", "")
        token = header.removeprefix("Bearer ").strip() if header.lower().startswith("bearer ") else ""
        if not token or token != settings.demo_auth_token:
            raise UnauthorizedError(
                "Missing or invalid demo bearer token. Send 'Authorization: Bearer <DEMO_AUTH_TOKEN>' "
                "(demo authentication is for development only)."
            )
        email = (request.headers.get("x-demo-user") or settings.demo_default_user_email).strip().lower()
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            raise UnauthorizedError(f"Unknown demo user '{email}'.")
        return AuthContext(user=user, mode="demo", is_demo=True)


class GitHubIdentityProvider(IdentityProvider):
    """Verifies a GitHub user access token via GET /user (real mode).

    Limitation: full GitHub App user authorization (installation selection,
    token refresh, revocation handling) requires external OAuth app setup and
    is intentionally out of scope for this stage. This provider verifies the
    presented token and maps it to a local user record.
    """

    def authenticate(self, request: Request, settings: Settings, db: Session) -> AuthContext:
        header = request.headers.get("authorization", "")
        token = header.removeprefix("Bearer ").strip() if header.lower().startswith("bearer ") else ""
        if not token:
            raise UnauthorizedError("Missing GitHub user access token.")
        try:
            response = httpx.get(
                f"{settings.github_api_url.rstrip('/')}/user",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                },
                timeout=settings.github_request_timeout_seconds,
            )
        except httpx.HTTPError as exc:
            raise UnauthorizedError(f"Could not verify GitHub token: {exc}") from exc
        if response.status_code == 401:
            raise UnauthorizedError("GitHub token is invalid, expired, or revoked.")
        if response.status_code == 403:
            raise UnauthorizedError("GitHub token lacks required scopes or is rate limited.")
        if response.status_code != 200:
            raise UnauthorizedError(f"GitHub token verification failed (HTTP {response.status_code}).")
        payload = response.json()
        login = str(payload.get("login", "")).lower()
        user = db.scalar(select(User).where(User.github_login == login))
        if user is None:
            raise UnauthorizedError(
                f"GitHub user '{login}' is not provisioned in CodeSentry. Ask an administrator for access."
            )
        return AuthContext(user=user, mode="github", is_demo=False)


def get_identity_provider(settings: Settings) -> IdentityProvider:
    if settings.auth_mode == "github-session":
        # Imported here to avoid a circular import.
        from app.services.github.session_provider import (
            GitHubSessionIdentityProvider,
        )

        return GitHubSessionIdentityProvider()

    if settings.auth_mode == "github":
        return GitHubIdentityProvider()

    return DemoIdentityProvider()


def authenticate_request(request: Request, db: Session) -> AuthContext:
    settings: Settings = request.app.state.settings  # type: ignore[attr-defined]
    provider: IdentityProvider = request.app.state.identity_provider  # type: ignore[attr-defined]
    return provider.authenticate(request, settings, db)


def get_settings_instance() -> Settings:
    return get_settings()
