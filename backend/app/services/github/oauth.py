"""Helpers for the GitHub App user-authorization flow.

This module creates an authorization URL and the temporary values needed to
validate the callback. Session storage and token exchange are implemented
separately.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
from dataclasses import dataclass, field
from urllib.parse import urlencode


GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"


@dataclass(frozen=True)
class AuthorizationRequest:
    """Temporary values for one GitHub authorization attempt."""

    url: str = field(repr=False)
    state: str = field(repr=False)
    code_verifier: str = field(repr=False)


def create_authorization_request(
    client_id: str,
    callback_url: str,
) -> AuthorizationRequest:
    """Create an authorization URL with random state and PKCE S256."""
    if not client_id or not callback_url:
        raise ValueError("GitHub client ID and callback URL are required.")

    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(48)

    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

    params = {
        "client_id": client_id,
        "redirect_uri": callback_url,
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }

    return AuthorizationRequest(
        url=f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}",
        state=state,
        code_verifier=code_verifier,
    )


def state_matches(expected: str, received: str) -> bool:
    """Compare callback state against the value for the login attempt."""
    if not expected or not received:
        return False

    return secrets.compare_digest(expected, received)