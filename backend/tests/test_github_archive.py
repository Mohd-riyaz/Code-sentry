"""Tests for GitHub revision archive downloads."""

from types import SimpleNamespace

import httpx
import pytest

from app.services.github.base import GitHubError
from app.services.github.github_app import GitHubAppAdapter


COMMIT_SHA = "0123456789abcdef0123456789abcdef01234567"


def make_adapter(monkeypatch):
    """Create an adapter without loading a real private key."""
    adapter = object.__new__(GitHubAppAdapter)
    adapter.api_url = "https://api.github.com"
    adapter.timeout = 20.0

    monkeypatch.setattr(
        adapter,
        "get_repository",
        lambda full_name: SimpleNamespace(
            full_name="example/repository",
            installation_id=123,
        ),
    )
    monkeypatch.setattr(
        adapter,
        "installation_token",
        lambda installation_id: "test-token",
    )

    return adapter


def test_download_follows_trusted_redirect_without_forwarding_token(
    monkeypatch,
):
    adapter = make_adapter(monkeypatch)
    requests_seen = []

    def handler(request):
        requests_seen.append(request)

        if request.url.host == "api.github.com":
            assert request.headers["authorization"] == "Bearer test-token"

            return httpx.Response(
                302,
                headers={
                    "location": (
                        "https://codeload.github.com/"
                        "example/repository/legacy.zip/" + COMMIT_SHA
                    )
                },
            )

        assert request.url.host == "codeload.github.com"
        assert "authorization" not in request.headers

        return httpx.Response(200, content=b"test-archive-bytes")

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    monkeypatch.setattr(
        "app.services.github.github_app.httpx.Client",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )

    result = adapter.download_revision_archive(
        "example/repository",
        COMMIT_SHA,
    )

    assert result == b"test-archive-bytes"
    assert len(requests_seen) == 2
    assert requests_seen[0].url.path.endswith(f"/zipball/{COMMIT_SHA}")


def test_download_rejects_invalid_commit_sha(monkeypatch):
    adapter = make_adapter(monkeypatch)

    with pytest.raises(GitHubError, match="40-character commit SHA"):
        adapter.download_revision_archive(
            "example/repository",
            "main",
        )


def test_download_rejects_untrusted_redirect(monkeypatch):
    adapter = make_adapter(monkeypatch)

    def handler(request):
        return httpx.Response(
            302,
            headers={"location": "https://example.com/archive.zip"},
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    monkeypatch.setattr(
        "app.services.github.github_app.httpx.Client",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )

    with pytest.raises(GitHubError, match="untrusted"):
        adapter.download_revision_archive(
            "example/repository",
            COMMIT_SHA,
        )
def test_download_rejects_oversized_archive(monkeypatch):
    adapter = make_adapter(monkeypatch)

    def handler(request):
        if request.url.host == "api.github.com":
            return httpx.Response(
                302,
                headers={
                    "location": (
                        "https://codeload.github.com/"
                        "example/repository/legacy.zip/" + COMMIT_SHA
                    )
                },
            )

        return httpx.Response(200, content=b"12345")

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    monkeypatch.setattr(
        "app.services.github.github_app.MAX_ARCHIVE_BYTES",
        4,
    )
    monkeypatch.setattr(
        "app.services.github.github_app.httpx.Client",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )

    with pytest.raises(GitHubError, match="exceeds"):
        adapter.download_revision_archive(
            "example/repository",
            COMMIT_SHA,
        )


def test_download_reports_missing_revision(monkeypatch):
    from app.services.github.base import GitHubNotFoundError

    adapter = make_adapter(monkeypatch)

    def handler(request):
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    monkeypatch.setattr(
        "app.services.github.github_app.httpx.Client",
        lambda **kwargs: real_client(transport=transport, **kwargs),
    )

    with pytest.raises(GitHubNotFoundError):
        adapter.download_revision_archive(
            "example/repository",
            COMMIT_SHA,
        )