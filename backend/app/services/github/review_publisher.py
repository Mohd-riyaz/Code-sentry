"""Submit an explicitly approved review using a GitHub user token."""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx


GITHUB_API_URL = "https://api.github.com"
API_VERSION = "2022-11-28"


class ReviewPublishError(Exception):
    """GitHub rejected the review or the request could not be prepared."""


class ReviewPublishOutcomeUnknown(ReviewPublishError):
    """GitHub may have received the request, but its outcome is unknown."""


@dataclass(frozen=True)
class ReviewComment:
    path: str
    line: int
    body: str


@dataclass(frozen=True)
class PublishedReview:
    github_review_id: int
    html_url: str


def publish_github_review(
    *,
    access_token: str,
    full_name: str,
    pull_number: int,
    head_sha: str,
    comments: list[ReviewComment],
    timeout_seconds: float = 20.0,
) -> PublishedReview:
    """Submit selected comments as a COMMENT review.

    The caller must authenticate and authorize the user, check the current PR
    revision and comment locations, and prevent duplicate submissions.

    A timeout or connection failure after sending is ambiguous: callers must
    not automatically retry, because GitHub may already have created the
    review.
    """
    if not access_token:
        raise ReviewPublishError("A GitHub user token is required.")

    parts = full_name.split("/")

    if len(parts) != 2 or any(
        not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
        or part in {".", ".."}
        for part in parts
    ):
        raise ReviewPublishError("Invalid repository name.")

    if (
        isinstance(pull_number, bool)
        or not isinstance(pull_number, int)
        or pull_number <= 0
    ):
        raise ReviewPublishError("Invalid pull request number.")

    if not re.fullmatch(r"[0-9a-fA-F]{40}", head_sha):
        raise ReviewPublishError("A full head commit SHA is required.")

    if not 1 <= len(comments) <= 30:
        raise ReviewPublishError(
            "Select between 1 and 30 comments."
        )

    for comment in comments:
        if (
            not comment.path
            or isinstance(comment.line, bool)
            or not isinstance(comment.line, int)
            or comment.line <= 0
            or not comment.body.strip()
            or len(comment.body) > 8_000
        ):
            raise ReviewPublishError("Invalid review comment.")

    owner, repository = parts

    url = (
        f"{GITHUB_API_URL}/repos/{owner}/{repository}"
        f"/pulls/{pull_number}/reviews"
    )

    payload = {
        "commit_id": head_sha.lower(),
        "event": "COMMENT",
        "body": "AI-generated review suggestions, selected by a CodeSentry user.",
        "comments": [
            {
                "path": comment.path,
                "line": comment.line,
                "side": "RIGHT",
                "body": comment.body,
            }
            for comment in comments
        ],
    }

    try:
        response = httpx.post(
            url,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": API_VERSION,
            },
            json=payload,
            timeout=timeout_seconds,
            follow_redirects=False,
        )
    except httpx.HTTPError:
        raise ReviewPublishOutcomeUnknown(
            "GitHub did not confirm whether the review was published."
        ) from None

    if response.status_code != 200:
        # Server errors can occur after GitHub has processed a request.
        if response.status_code >= 500:
            raise ReviewPublishOutcomeUnknown(
                "GitHub returned a server error; the review outcome is unknown."
            )

        raise ReviewPublishError(
            f"GitHub rejected the review (HTTP {response.status_code})."
        )

    try:
        data = response.json()
    except ValueError:
        raise ReviewPublishOutcomeUnknown(
            "GitHub returned an unreadable response; the review outcome is unknown."
        ) from None

    review_id = data.get("id") if isinstance(data, dict) else None
    html_url = data.get("html_url") if isinstance(data, dict) else None

    if (
        isinstance(review_id, bool)
        or not isinstance(review_id, int)
        or review_id <= 0
        or not isinstance(html_url, str)
        or not html_url
    ):
        raise ReviewPublishOutcomeUnknown(
            "GitHub returned an incomplete response; the review outcome is unknown."
        )

    return PublishedReview(
        github_review_id=review_id,
        html_url=html_url,
    )