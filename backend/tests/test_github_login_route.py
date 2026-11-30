"""Tests for the disabled-by-default GitHub login-start route."""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient


CALLBACK = "http://localhost:8000/api/auth/github/callback"


class FakeRedis:
    def close(self):
        pass


class FakeAttemptStore:
    def __init__(self, client):
        self.client = client

    def create(self, authorization):
        assert authorization.state
        assert authorization.code_verifier
        return "b" * 43


def test_login_route_is_disabled_by_default(client):
    response = client.get(
        "/api/auth/github/login",
        follow_redirects=False,
    )

    assert response.status_code == 404


def test_local_login_start_sets_binding_and_redirects(app_factory, monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.github_login.redis.Redis.from_url",
        lambda *args, **kwargs: FakeRedis(),
    )
    monkeypatch.setattr(
        "app.api.routes.github_login.OAuthAttemptStore",
        FakeAttemptStore,
    )

    app = app_factory(
        ENVIRONMENT="local",
        AUTH_MODE="github-session",
        GITHUB_LOGIN_TEST_ENABLED="true",
        GITHUB_CLIENT_ID="test-client-id",
        GITHUB_CLIENT_SECRET="test-secret",
        GITHUB_USER_CALLBACK_URL=CALLBACK,
        SESSION_ENCRYPTION_KEY="test-key",
    )

    with TestClient(app) as client:
        response = client.get(
            "/api/auth/github/login",
            follow_redirects=False,
        )

    assert response.status_code == 302

    location = urlsplit(response.headers["location"])
    params = parse_qs(location.query)

    assert location.scheme == "https"
    assert location.netloc == "github.com"
    assert location.path == "/login/oauth/authorize"
    assert params["client_id"] == ["test-client-id"]
    assert params["redirect_uri"] == [CALLBACK]
    assert params["code_challenge_method"] == ["S256"]
    assert "state" in params
    assert "code_challenge" in params
    assert "test-secret" not in response.headers["location"]

    cookie = response.headers["set-cookie"].lower()

    assert "codesentry_oauth_binding=" in cookie
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "path=/api/auth/github/callback" in cookie
    assert response.headers["cache-control"] == "no-store"

def test_callback_creates_session_and_rejects_replay(app_factory, monkeypatch):
    from types import SimpleNamespace

    from app.services.github.oauth_exchange import GitHubUserToken

    attempts = {}

    class TestAttemptStore:
        def __init__(self, client):
            self.client = client

        def create(self, authorization):
            binding = "b" * 43
            attempts[authorization.state] = (
                binding,
                authorization.code_verifier,
            )
            return binding

        def consume(self, state, binding):
            attempt = attempts.get(state)

            if attempt is None or attempt[0] != binding:
                return None

            del attempts[state]
            return attempt[1]

    class TestSessionStore:
        def __init__(self, client, key):
            self.client = client

        def create(self, github_user_id, token):
            assert github_user_id == 12345
            assert token.access_token == "fake-access-token"
            return "s" * 43

    monkeypatch.setattr(
        "app.api.routes.github_login.redis.Redis.from_url",
        lambda *args, **kwargs: FakeRedis(),
    )
    monkeypatch.setattr(
        "app.api.routes.github_login.OAuthAttemptStore",
        TestAttemptStore,
    )
    monkeypatch.setattr(
        "app.api.routes.github_login.GitHubSessionStore",
        TestSessionStore,
    )
    monkeypatch.setattr(
        "app.api.routes.github_login.exchange_authorization_code",
        lambda **kwargs: GitHubUserToken(
            access_token="fake-access-token",
            expires_in=300,
        ),
    )
    monkeypatch.setattr(
        "app.api.routes.github_login.get_github_user_identity",
        lambda token, **kwargs: SimpleNamespace(github_user_id=12345),
    )
    monkeypatch.setattr(
        "app.api.routes.github_login.get_or_create_github_user",
        lambda db, identity: SimpleNamespace(id="local-user"),
    )

    app = app_factory(
        ENVIRONMENT="local",
        AUTH_MODE="github-session",
        GITHUB_LOGIN_TEST_ENABLED="true",
        GITHUB_CLIENT_ID="test-client-id",
        GITHUB_CLIENT_SECRET="test-secret",
        GITHUB_USER_CALLBACK_URL=CALLBACK,
        SESSION_ENCRYPTION_KEY="test-key",
    )

    with TestClient(app) as client:
        start = client.get(
            "/api/auth/github/login",
            follow_redirects=False,
        )

        state = parse_qs(
            urlsplit(start.headers["location"]).query
        )["state"][0]

        callback = client.get(
            "/api/auth/github/callback",
            params={"code": "fake-code", "state": state},
            follow_redirects=False,
        )

        assert callback.status_code == 302
        assert callback.headers["location"] == "http://localhost:5174/"
        assert client.cookies.get("codesentry_session") == "s" * 43

        # The same state must not create a second session.
        replay = client.get(
            "/api/auth/github/callback",
            params={"code": "fake-code", "state": state},
            follow_redirects=False,
        )

        assert replay.status_code == 400
def test_logout_requires_origin_and_revokes_session(app_factory, monkeypatch):
    revoked = []

    class LogoutSessionStore:
        def __init__(self, client, key):
            pass

        def revoke(self, session_id):
            revoked.append(session_id)

    monkeypatch.setattr(
        "app.api.routes.github_login.redis.Redis.from_url",
        lambda *args, **kwargs: FakeRedis(),
    )
    monkeypatch.setattr(
        "app.api.routes.github_login.GitHubSessionStore",
        LogoutSessionStore,
    )

    app = app_factory(
        ENVIRONMENT="local",
        AUTH_MODE="github-session",
        GITHUB_LOGIN_TEST_ENABLED="true",
        GITHUB_CLIENT_ID="test-client-id",
        GITHUB_CLIENT_SECRET="test-secret",
        GITHUB_USER_CALLBACK_URL=CALLBACK,
        SESSION_ENCRYPTION_KEY="test-key",
    )

    allowed_origin = app.state.settings.cors_origin_list[0]

    with TestClient(app) as client:
        client.cookies.set("codesentry_session", "s" * 43)

        blocked = client.post("/api/auth/github/logout")
        assert blocked.status_code == 403
        assert revoked == []

        response = client.post(
            "/api/auth/github/logout",
            headers={"Origin": allowed_origin},
        )

        assert response.status_code == 204
        assert revoked == ["s" * 43]
        assert "max-age=0" in response.headers["set-cookie"].lower()