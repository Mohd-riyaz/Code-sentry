"""Tests for origin checks in GitHub session mode."""

from fastapi.testclient import TestClient


def test_unsafe_request_without_origin_is_rejected(app_factory):
    app = app_factory(AUTH_MODE="github-session")

    with TestClient(app) as client:
        response = client.post(
            "/api/reviews",
            json={"pullRequestId": "pr-1"},
        )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_origin_denied"


def test_unsafe_request_from_unknown_origin_is_rejected(app_factory):
    app = app_factory(AUTH_MODE="github-session")

    with TestClient(app) as client:
        response = client.post(
            "/api/reviews",
            headers={"Origin": "https://untrusted.example"},
            json={"pullRequestId": "pr-1"},
        )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_origin_denied"


def test_allowed_origin_still_requires_authentication(app_factory):
    app = app_factory(AUTH_MODE="github-session")
    allowed_origin = app.state.settings.cors_origin_list[0]

    with TestClient(app) as client:
        response = client.post(
            "/api/reviews",
            headers={"Origin": allowed_origin},
            json={"pullRequestId": "pr-1"},
        )

    # The origin passes the middleware, but no session cookie was supplied.
    assert response.status_code == 401

def test_session_mode_allows_credentials_for_configured_origin(app_factory):
    app = app_factory(AUTH_MODE="github-session")
    allowed_origin = app.state.settings.cors_origin_list[0]

    with TestClient(app) as client:
        response = client.options(
            "/api/repositories",
            headers={
                "Origin": allowed_origin,
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == allowed_origin
    assert response.headers["access-control-allow-credentials"] == "true"