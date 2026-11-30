"""Read repository access for a GitHub App user access token."""

from __future__ import annotations

from contextlib import nullcontext

import httpx


GITHUB_API_URL = "https://api.github.com"
PAGE_SIZE = 100
MAX_PAGES = 100


class GitHubUserAccessError(Exception):
    """The user's GitHub repository access could not be determined."""


def _positive_id(value: object) -> int:
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value <= 0
    ):
        raise GitHubUserAccessError(
            "GitHub returned an invalid resource ID."
        )

    return value


def _read_pages(
    client: httpx.Client,
    path: str,
    item_key: str,
    access_token: str,
) -> list[dict]:
    """Read all pages for one GitHub list endpoint or fail."""
    all_items: list[dict] = []

    for page in range(1, MAX_PAGES + 1):
        try:
            response = client.get(
                f"{GITHUB_API_URL}{path}",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                },
                params={
                    "per_page": PAGE_SIZE,
                    "page": page,
                },
            )
        except httpx.HTTPError:
            raise GitHubUserAccessError(
                "Could not contact GitHub to check repository access."
            ) from None

        if response.status_code != 200:
            raise GitHubUserAccessError(
                "GitHub repository access check failed "
                f"(HTTP {response.status_code})."
            )

        try:
            payload = response.json()
        except ValueError:
            raise GitHubUserAccessError(
                "GitHub returned invalid repository access data."
            ) from None

        if not isinstance(payload, dict):
            raise GitHubUserAccessError(
                "GitHub returned invalid repository access data."
            )

        items = payload.get(item_key)

        if not isinstance(items, list) or any(
            not isinstance(item, dict) for item in items
        ):
            raise GitHubUserAccessError(
                "GitHub returned an invalid repository access list."
            )

        all_items.extend(items)

        if len(items) < PAGE_SIZE:
            return all_items

    # Do not present a potentially incomplete list as complete.
    raise GitHubUserAccessError(
        "GitHub repository access exceeded the pagination limit."
    )


def get_user_visible_repository_ids(
    access_token: str,
    *,
    timeout_seconds: float = 20.0,
    client: httpx.Client | None = None,
) -> set[int]:
    """Return repository IDs accessible to both the user and GitHub App."""
    if not access_token:
        raise GitHubUserAccessError(
            "A GitHub user access token is required."
        )

    client_context = (
        nullcontext(client)
        if client is not None
        else httpx.Client(
            timeout=timeout_seconds,
            follow_redirects=False,
        )
    )

    with client_context as active_client:
        installations = _read_pages(
            active_client,
            "/user/installations",
            "installations",
            access_token,
        )

        repository_ids: set[int] = set()

        for installation in installations:
            installation_id = _positive_id(installation.get("id"))

            repositories = _read_pages(
                active_client,
                f"/user/installations/{installation_id}/repositories",
                "repositories",
                access_token,
            )

            for repository in repositories:
                repository_ids.add(_positive_id(repository.get("id")))

        return repository_ids