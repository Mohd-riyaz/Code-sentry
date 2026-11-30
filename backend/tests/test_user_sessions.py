"""Redis integration tests for encrypted GitHub user sessions."""

from __future__ import annotations

import os

import pytest
from cryptography.fernet import Fernet
from redis import Redis

from app.services.github.oauth_exchange import GitHubUserToken
from app.services.github.user_sessions import GitHubSessionStore


@pytest.fixture
def redis_client():
    url = os.environ.get("CODESENTRY_TEST_REDIS_URL")

    if not url:
        pytest.skip(
            "Set CODESENTRY_TEST_REDIS_URL to run Redis integration tests."
        )

    client = Redis.from_url(url)
    client.ping()

    yield client

    client.close()


@pytest.fixture
def store(redis_client):
    key = Fernet.generate_key().decode("ascii")
    return GitHubSessionStore(redis_client, key)


def test_session_is_encrypted_and_can_be_read(store, redis_client):
    token = GitHubUserToken(
        access_token="test-access-token",
        refresh_token="test-refresh-token",
        expires_in=300,
    )

    session_id = store.create(12345, token)

    try:
        raw_value = redis_client.get(store._key(session_id))

        assert raw_value is not None
        assert b"test-access-token" not in raw_value
        assert b"test-refresh-token" not in raw_value

        session = store.get(session_id)

        assert session is not None
        assert session.github_user_id == 12345
        assert session.access_token == "test-access-token"
        assert "test-access-token" not in repr(session)

        assert 0 < redis_client.ttl(store._key(session_id)) <= 300
    finally:
        store.revoke(session_id)


def test_session_can_be_revoked(store):
    token = GitHubUserToken(access_token="test-access-token")

    session_id = store.create(12345, token)
    store.revoke(session_id)

    assert store.get(session_id) is None


def test_expired_session_cannot_be_read(store, redis_client):
    token = GitHubUserToken(access_token="test-access-token")
    session_id = store.create(12345, token)

    try:
        redis_client.expire(store._key(session_id), 0)
        assert store.get(session_id) is None
    finally:
        store.revoke(session_id)


def test_invalid_session_id_is_rejected(store):
    assert store.get("../invalid") is None


def test_expired_token_cannot_create_session(store):
    token = GitHubUserToken(
        access_token="test-access-token",
        expires_in=0,
    )

    with pytest.raises(ValueError, match="expired"):
        store.create(12345, token)