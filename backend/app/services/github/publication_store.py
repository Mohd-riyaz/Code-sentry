"""Persist GitHub review publication attempts."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import ConflictError, NotFoundError
from app.db.session import session_scope
from app.models.review_publication import ReviewPublication
from app.services.repositories import new_id


def reserve_publication(
    factory: sessionmaker[Session],
    *,
    review_run_id: str,
    requested_by_user_id: str,
    head_sha: str,
    finding_ids: list[str],
) -> str:
    """Commit a reservation before any request is sent to GitHub.

    The database's unique constraint prevents concurrent attempts for the
    same review. A reservation is never automatically retried or deleted.
    """
    publication_id = new_id("pub")

    try:
        with session_scope(factory) as db:
            db.add(
                ReviewPublication(
                    id=publication_id,
                    review_run_id=review_run_id,
                    requested_by_user_id=requested_by_user_id,
                    head_sha=head_sha,
                    finding_ids=list(finding_ids),
                    status="sending",
                )
            )
            db.flush()

    except IntegrityError as exc:
        # A conflicting or invalid record must not trigger a GitHub request.
        raise ConflictError(
            "A publication attempt already exists or could not be recorded."
        ) from exc

    return publication_id


def complete_publication(
    factory: sessionmaker[Session],
    *,
    publication_id: str,
    status: str,
    github_review_id: int | None = None,
    github_review_url: str | None = None,
    message: str | None = None,
) -> None:
    """Record a confirmed or uncertain outcome in a new transaction."""
    if status not in {"published", "rejected", "outcome-unknown"}:
        raise ValueError("Invalid publication status.")

    if status == "published" and (
        github_review_id is None or not github_review_url
    ):
        raise ValueError(
            "A published review requires a GitHub ID and URL."
        )

    with session_scope(factory) as db:
        publication = db.get(ReviewPublication, publication_id)

        if publication is None:
            raise NotFoundError("Publication record was not found.")

        if publication.status != "sending":
            raise ConflictError(
                "Publication outcome has already been recorded."
            )

        publication.status = status
        publication.github_review_id = github_review_id
        publication.github_review_url = github_review_url
        publication.message = message
        publication.completed_at = datetime.now(UTC)