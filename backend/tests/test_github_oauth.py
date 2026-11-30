"""Tests for GitHub authorization request helpers."""

from __future__ import annotations

import base64
import hashlib
from urllib.parse import parse_qs, urlsplit

import pytest

from app.services.github.oauth import (
    create_authorization_request,
    state_matches,
)


CALLBACK = "http://localhost:8000/api/auth/github/callback"


def test_authorization_url_contains_state_and_pkce():
    request = create_authorization_request("test-client-id", CALLBACK)
    url = urlsplit(request.url)
    params = parse_qs(url.query)

    assert url.scheme == "https"
    assert url.netloc == "github.com"
    assert url.path == "/login/oauth/authorize"

    assert params["client_id"] == ["test-client-id"]
    assert params["redirect_uri"] == [CALLBACK]
    assert params["state"] == [request.state]
    assert params["code_challenge_method"] == ["S256"]

    digest = hashlib.sha256(
        request.code_verifier.encode("ascii")
    ).digest()

    expected_challenge = (
        base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    )

    assert params["code_challenge"] == [expected_challenge]


def test_each_authorization_attempt_has_new_values():
    first = create_authorization_request("test-client-id", CALLBACK)
    second = create_authorization_request("test-client-id", CALLBACK)

    assert first.state != second.state
    assert first.code_verifier != second.code_verifier


def test_state_must_match():
    assert state_matches("expected-state", "expected-state")
    assert not state_matches("expected-state", "different-state")
    assert not state_matches("", "")


def test_temporary_values_are_hidden_from_repr():
    request = create_authorization_request("test-client-id", CALLBACK)

    assert request.state not in repr(request)
    assert request.code_verifier not in repr(request)
    assert request.url not in repr(request)


@pytest.mark.parametrize(
    ("client_id", "callback"),
    [
        ("", CALLBACK),
        ("test-client-id", ""),
    ],
)
def test_missing_configuration_is_rejected(client_id, callback):
    with pytest.raises(ValueError):
        create_authorization_request(client_id, callback)