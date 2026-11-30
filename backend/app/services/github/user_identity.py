"""Retrieve the GitHub identity associated with a user access token."""

from __future__ import annotations

from dataclasses import dataclass

import httpx


GITHUB_USER_URL = "https://api.github.com/user"


class GitHubIdentityError(Exception):
    """GitHub user identity could not be verified."""


@dataclass(frozen=True)
class GitHubUserIdentity:
    github_user_id: int
    login: str
    display_name: str | None


def get_github_user_identity(
    access_token: str,
    *,
    timeout_seconds: float = 20.0,
) -> GitHubUserIdentity:
    """Verify a user token and retrieve the associated GitHub identity."""
    if not access_token:
        raise GitHubIdentityError("A GitHub user token is required.")

    try:
        response = httpx.get(
            GITHUB_USER_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            timeout=timeout_seconds,
            follow_redirects=False,
        )
    except httpx.HTTPError:
        raise GitHubIdentityError(
            "Could not contact GitHub to verify the user."
        ) from None

    if response.status_code != 200:
        raise GitHubIdentityError(
            f"GitHub user verification failed (HTTP {response.status_code})."
        )

    try:
        body = response.json()
    except ValueError:
        raise GitHubIdentityError(
            "GitHub returned an invalid user response."
        ) from None

    if not isinstance(body, dict):
        raise GitHubIdentityError("GitHub returned invalid user data.")

    user_id = body.get("id")
    login = body.get("login")
    display_name = body.get("name")

    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or user_id <= 0
        or not isinstance(login, str)
        or not login.strip()
    ):
        raise GitHubIdentityError("GitHub returned invalid user identity data.")

    if display_name is not None and not isinstance(display_name, str):
        raise GitHubIdentityError("GitHub returned invalid user identity data.")

    return GitHubUserIdentity(
        github_user_id=user_id,
        login=login,
        display_name=display_name,
    )