"""Exchange a GitHub authorization code for a user access token.

Tokens are returned to the caller and must remain server-side. This module
does not log or persist tokens.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import httpx


GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"


class OAuthExchangeError(Exception):
    """GitHub authorization could not be completed."""


@dataclass(frozen=True)
class GitHubUserToken:
    access_token: str = field(repr=False)
    refresh_token: str | None = field(default=None, repr=False)
    expires_in: int | None = None
    refresh_token_expires_in: int | None = None


def _optional_seconds(value: object) -> int | None:
    if value is None:
        return None

    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise OAuthExchangeError("GitHub returned invalid token expiry data.")

    return value


def exchange_authorization_code(
    *,
    client_id: str,
    client_secret: str,
    callback_url: str,
    code: str,
    code_verifier: str,
    timeout_seconds: float = 20.0,
) -> GitHubUserToken:
    """Exchange a one-time authorization code using PKCE."""
    if not all((client_id, client_secret, callback_url, code, code_verifier)):
        raise OAuthExchangeError("GitHub authorization configuration is incomplete.")

    try:
        response = httpx.post(
            GITHUB_TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": callback_url,
                "code": code,
                "code_verifier": code_verifier,
            },
            timeout=timeout_seconds,
            follow_redirects=False,
        )
    except httpx.HTTPError as exc:
        raise OAuthExchangeError(
            "Could not connect to GitHub to complete authorization."
        ) from exc

    if response.status_code != 200:
        raise OAuthExchangeError(
            f"GitHub authorization failed with HTTP {response.status_code}."
        )

    try:
        body = response.json()
    except ValueError as exc:
        raise OAuthExchangeError(
            "GitHub returned an invalid authorization response."
        ) from exc

    if not isinstance(body, dict) or body.get("error"):
        raise OAuthExchangeError("GitHub did not grant authorization.")

    access_token = body.get("access_token")
    token_type = body.get("token_type")
    refresh_token = body.get("refresh_token")

    if not isinstance(access_token, str) or not access_token:
        raise OAuthExchangeError("GitHub did not return an access token.")

    if not isinstance(token_type, str) or token_type.lower() != "bearer":
        raise OAuthExchangeError("GitHub returned an invalid token type.")

    if refresh_token is not None and (
        not isinstance(refresh_token, str) or not refresh_token
    ):
        raise OAuthExchangeError("GitHub returned invalid refresh token data.")

    return GitHubUserToken(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=_optional_seconds(body.get("expires_in")),
        refresh_token_expires_in=_optional_seconds(
            body.get("refresh_token_expires_in")
        ),
    )