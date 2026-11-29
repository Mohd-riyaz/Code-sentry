"""Authentication and repository authorization boundary tests."""

from __future__ import annotations


def test_missing_token_is_unauthorized(client):
    client.headers.pop("Authorization")
    response = client.get("/api/repositories")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_invalid_demo_token_is_unauthorized(client):
    response = client.get("/api/repositories", headers={"Authorization": "Bearer wrong-token"})
    assert response.status_code == 401


def test_auth_config_labels_demo_mode(client):
    response = client.get("/api/auth/config")
    assert response.status_code == 200
    body = response.json()
    assert body["authMode"] == "demo"
    assert body["isDemo"] is True
    assert "NOT production-ready" in body["demoNotice"]
    assert body["capabilities"]["githubIsMock"] is True
    assert body["capabilities"]["sandboxIsSimulated"] is True
    assert body["capabilities"]["githubWrites"] == "disabled"


def test_me_returns_demo_user(client):
    response = client.get("/api/me")
    assert response.status_code == 200
    assert response.json()["email"] == "demo@codesentry.local"
    assert response.json()["isDemoUser"] is True


def test_other_user_cannot_access_demo_repositories(other_client):
    """Authorization boundary: user B sees none of user A's repositories."""
    response = other_client.get("/api/repositories")
    assert response.status_code == 200
    assert response.json() == []


def test_other_user_cannot_access_repositories_by_id(client, other_client):
    repos = client.get("/api/repositories").json()
    repo_id = repos[0]["id"]
    response = other_client.get(f"/api/repositories/{repo_id}")
    # 404 (not 403) so existence is not leaked.
    assert response.status_code == 404


def test_other_user_cannot_access_reviews_or_audit(client, other_client):
    review = client.post("/api/reviews", json={"pullRequestId": "pr-1"}).json()
    review_id = review["id"]

    assert other_client.get(f"/api/reviews/{review_id}").status_code == 404
    assert other_client.get(f"/api/reviews/{review_id}/findings").status_code == 404
    assert other_client.get(f"/api/reviews/{review_id}/audit-events").status_code == 404


def test_other_user_cannot_decide_patches(client, other_client):
    review = client.post("/api/reviews", json={"pullRequestId": "pr-1"}).json()
    finding = client.get(f"/api/reviews/{review['id']}/findings").json()[0]
    patch = client.post(f"/api/findings/{finding['id']}/patches", json={}).json()

    response = other_client.post(f"/api/patches/{patch['id']}/decision", json={"decision": "accept"})
    assert response.status_code == 404


def test_github_mode_requires_configuration(app_factory):
    app = app_factory(AUTH_MODE="github")
    from fastapi.testclient import TestClient

    with TestClient(app) as test_client:
        response = test_client.get("/api/repositories", headers={"Authorization": "Bearer x"})
        # GitHub token verification is attempted; an invalid token is rejected
        # without leaking anything.
        assert response.status_code in (401, 502, 504)


def test_other_user_cannot_start_validation(client, other_client):
    review = client.post("/api/reviews", json={"pullRequestId": "pr-1"}).json()
    finding = client.get(f"/api/reviews/{review['id']}/findings").json()[0]
    patch = client.post(f"/api/findings/{finding['id']}/patches", json={}).json()
    client.post(f"/api/patches/{patch['id']}/decision", json={"decision": "accept"})

    response = other_client.post(f"/api/patches/{patch['id']}/validation")
    assert response.status_code == 404
