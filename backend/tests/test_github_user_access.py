"""Tests for user-specific GitHub App repository access."""

from __future__ import annotations

import httpx
import pytest

from app.services.github.user_access import (
    GitHubUserAccessError,
    get_user_visible_repository_ids,
)


def test_returns_repositories_visible_to_the_user():
    requests_seen = []

    def handler(request):
        requests_seen.append(request)

        assert request.url.host == "api.github.com"
        assert request.headers["authorization"] == "Bearer test-user-token"

        if request.url.path == "/user/installations":
            return httpx.Response(
                200,
                json={"installations": [{"id": 10}, {"id": 20}]},
            )

        if request.url.path == "/user/installations/10/repositories":
            return httpx.Response(
                200,
                json={"repositories": [{"id": 100}, {"id": 200}]},
            )

        if request.url.path == "/user/installations/20/repositories":
            return httpx.Response(
                200,
                json={"repositories": [{"id": 200}, {"id": 300}]},
            )

        return httpx.Response(404)

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
    ) as client:
        ids = get_user_visible_repository_ids(
            "test-user-token",
            client=client,
        )

    assert ids == {100, 200, 300}
    assert len(requests_seen) == 3


def test_no_installations_returns_empty_set():
    def handler(request):
        return httpx.Response(200, json={"installations": []})

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
    ) as client:
        ids = get_user_visible_repository_ids(
            "test-user-token",
            client=client,
        )

    assert ids == set()


def test_access_error_does_not_return_partial_results():
    def handler(request):
        if request.url.path == "/user/installations":
            return httpx.Response(
                200,
                json={"installations": [{"id": 10}, {"id": 20}]},
            )

        if request.url.path == "/user/installations/10/repositories":
            return httpx.Response(
                200,
                json={"repositories": [{"id": 100}]},
            )

        return httpx.Response(403)

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
    ) as client:
        with pytest.raises(GitHubUserAccessError, match="HTTP 403"):
            get_user_visible_repository_ids(
                "test-user-token",
                client=client,
            )


def test_invalid_repository_id_is_rejected():
    def handler(request):
        if request.url.path == "/user/installations":
            return httpx.Response(
                200,
                json={"installations": [{"id": 10}]},
            )

        return httpx.Response(
            200,
            json={"repositories": [{"id": "not-an-integer"}]},
        )

    with httpx.Client(
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
    ) as client:
        with pytest.raises(GitHubUserAccessError, match="invalid resource ID"):
            get_user_visible_repository_ids(
                "test-user-token",
                client=client,
            )