"""Integration tests for short-lived OAuth attempts in Redis."""

from __future__ import annotations

import os

import pytest
from redis import Redis

from app.services.github.oauth import create_authorization_request
from app.services.github.oauth_attempts import OAuthAttemptStore


CALLBACK = "http://localhost:8000/api/auth/github/callback"


@pytest.fixture
def redis_client():
    url = os.environ.get("CODESENTRY_TEST_REDIS_URL")

    if not url:
        pytest.skip("Set CODESENTRY_TEST_REDIS_URL to run Redis integration tests.")

    client = Redis.from_url(url)
    client.ping()

    yield client

    client.close()


def test_attempt_is_single_use(redis_client):
    store = OAuthAttemptStore(redis_client)
    request = create_authorization_request("test-client-id", CALLBACK)
    key = store._key(request.state)

    try:
        binding = store.create(request)

        assert store.consume(request.state, binding) == request.code_verifier
        assert store.consume(request.state, binding) is None
    finally:
        redis_client.delete(key)


def test_wrong_browser_does_not_consume_attempt(redis_client):
    store = OAuthAttemptStore(redis_client)
    request = create_authorization_request("test-client-id", CALLBACK)
    key = store._key(request.state)

    try:
        binding = store.create(request)
        wrong_binding = "a" * 43

        assert store.consume(request.state, wrong_binding) is None
        assert store.consume(request.state, binding) == request.code_verifier
    finally:
        redis_client.delete(key)


def test_expired_attempt_is_rejected(redis_client):
    store = OAuthAttemptStore(redis_client)
    request = create_authorization_request("test-client-id", CALLBACK)
    key = store._key(request.state)

    try:
        binding = store.create(request)

        # Expire this test key immediately.
        redis_client.expire(key, 0)

        assert store.consume(request.state, binding) is None
    finally:
        redis_client.delete(key)


def test_invalid_values_are_rejected(redis_client):
    store = OAuthAttemptStore(redis_client)

    assert store.consume("../invalid", "a" * 43) is None
    assert store.consume("a" * 43, "invalid") is None