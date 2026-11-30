"""Preview and publish selected AI review findings.

Previewing does not write to GitHub. Publishing requires an explicit request
and uses the signed-in user's GitHub session.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.core.errors import ConflictError, ValidationError
from app.core.security import authenticate_request
from app.models.enums import ReviewStatus
from app.models.repository import Repository
from app.models.review import Finding
from app.services.ai.base import LLMBadResponseError
from app.services.ai.pr_review import _added_lines
from app.services.github.publication_store import (
    complete_publication,
    reserve_publication,
)
from app.services.github.review_publisher import (
    ReviewComment,
    ReviewPublishError,
    ReviewPublishOutcomeUnknown,
    publish_github_review,
)
from app.services.github.session_token import get_session_access_token
from app.services.reviews import ReviewService


router = APIRouter(
    prefix="/api/reviews",
    tags=["review-publishing"],
)


class ReviewPreviewRequest(BaseModel):
    finding_ids: list[str] = Field(
        alias="findingIds",
        min_length=1,
        max_length=30,
    )


def _build_preview(
    *,
    review_id: str,
    finding_ids: list[str],
    user,
    container,
    db: Session,
) -> dict:
    """Authorize the review and prepare the selected findings."""
    review = ReviewService(db, container).get_review_for_user(
        user,
        review_id,
    )

    if review.status != ReviewStatus.COMPLETED.value:
        raise ConflictError(
            "The review must be completed before previewing."
        )

    if len(set(finding_ids)) != len(finding_ids):
        raise ValidationError(
            "Finding IDs must not contain duplicates."
        )

    findings = list(
        db.scalars(
            select(Finding).where(
                Finding.review_run_id == review.id,
                Finding.id.in_(finding_ids),
            )
        )
    )

    if len(findings) != len(finding_ids):
        raise ValidationError(
            "One or more findings do not belong to this review."
        )

    by_id = {finding.id: finding for finding in findings}
    selected = [by_id[finding_id] for finding_id in finding_ids]

    for finding in selected:
        if (
            finding.source != "ai-suggestion"
            or not finding.is_ai_generated
            or finding.source_tool == "mock"
        ):
            raise ValidationError(
                "Only real AI-generated review findings can be previewed."
            )

        if not finding.file_path or not finding.line_number:
            raise ValidationError(
                "Every selected finding must have a file and line number."
            )

    repository = db.get(Repository, review.repository_id)

    if repository is None:
        raise ConflictError(
            "The review repository is unavailable."
        )

    return {
        "reviewId": review.id,
        "repository": repository.full_name,
        "pullRequestNumber": review.pr_number,
        "headSha": review.head_sha,
        "comments": [
            {
                "findingId": finding.id,
                "path": finding.file_path,
                "line": finding.line_number,
                "severity": finding.severity,
                "title": finding.title,
                "description": finding.description,
                "suggestion": finding.suggestion,
            }
            for finding in selected
        ],
        "published": False,
    }


@router.post("/{review_id}/github-preview")
def preview_github_review(
    review_id: str,
    payload: ReviewPreviewRequest,
    request: Request,
    db: Session = Depends(get_db_dep),
) -> dict:
    """Preview selected AI findings without making a GitHub write."""
    auth = authenticate_request(request, db)
    container = request.app.state.container

    return _build_preview(
        review_id=review_id,
        finding_ids=payload.finding_ids,
        user=auth.user,
        container=container,
        db=db,
    )


@router.post("/{review_id}/github-publish")
def publish_selected_github_review(
    review_id: str,
    payload: ReviewPreviewRequest,
    request: Request,
    db: Session = Depends(get_db_dep),
) -> dict:
    """Publish selected findings after an explicit user request."""
    auth = authenticate_request(request, db)

    if auth.mode != "github-session" or auth.is_demo:
        raise ConflictError(
            "Publishing requires a GitHub user session."
        )

    container = request.app.state.container

    if container.github.is_mock:
        raise ConflictError(
            "Publishing is unavailable with the mock GitHub adapter."
        )

    preview = _build_preview(
        review_id=review_id,
        finding_ids=payload.finding_ids,
        user=auth.user,
        container=container,
        db=db,
    )

    review = ReviewService(db, container).get_review_for_user(
        auth.user,
        review_id,
    )

    repository = db.get(Repository, review.repository_id)

    if repository is None:
        raise ConflictError(
            "The review repository is unavailable."
        )

    current_pr = container.github.get_pull_request(
        repository.full_name,
        review.pr_number,
    )

    if (
        current_pr.base_sha != review.base_sha
        or current_pr.head_sha != review.head_sha
    ):
        raise ConflictError(
            "The pull request changed. Start a new review before publishing."
        )

    changed_files = container.github.list_revision_files(
        repository.full_name,
        review.base_sha,
        review.head_sha,
    )

    files_by_path = {
        changed_file.path: changed_file
        for changed_file in changed_files
    }

    comments: list[ReviewComment] = []

    for item in preview["comments"]:
        changed_file = files_by_path.get(item["path"])

        if changed_file is None or not changed_file.patch:
            raise ConflictError(
                "A selected finding no longer has a reviewable diff."
            )

        try:
            added_lines = _added_lines(changed_file.patch)
        except LLMBadResponseError:
            raise ConflictError(
                "A selected finding's diff could not be validated."
            ) from None

        if item["line"] not in added_lines:
            raise ConflictError(
                "A selected finding is not on an added line in the diff."
            )

        body = (
            f"**{item['severity'].upper()}: {item['title']}**\n\n"
            f"{item['description']}"
        )

        if item["suggestion"]:
            body += f"\n\n**Suggested fix:** {item['suggestion']}"

        body += (
            "\n\n_AI-generated suggestion; "
            "please verify before acting._"
        )

        if len(body) > 8_000:
            raise ValidationError(
                "A selected comment is too long to publish."
            )

        comments.append(
            ReviewComment(
                path=item["path"],
                line=item["line"],
                body=body,
            )
        )

    # The token remains server-side.
    access_token = get_session_access_token(request, auth.user)

    # The reservation is committed before contacting GitHub.
    publication_id = reserve_publication(
        container.session_factory,
        review_run_id=review.id,
        requested_by_user_id=auth.user.id,
        head_sha=review.head_sha,
        finding_ids=payload.finding_ids,
    )

    try:
        result = publish_github_review(
            access_token=access_token,
            full_name=repository.full_name,
            pull_number=review.pr_number,
            head_sha=review.head_sha,
            comments=comments,
        )

    except ReviewPublishOutcomeUnknown:
        complete_publication(
            container.session_factory,
            publication_id=publication_id,
            status="outcome-unknown",
            message=(
                "GitHub did not confirm the outcome. Check GitHub before "
                "attempting another publication."
            ),
        )

        return {
            "publicationId": publication_id,
            "status": "outcome-unknown",
            "message": (
                "Check the pull request on GitHub before retrying."
            ),
        }

    except ReviewPublishError as exc:
        complete_publication(
            container.session_factory,
            publication_id=publication_id,
            status="rejected",
            message=str(exc),
        )

        return {
            "publicationId": publication_id,
            "status": "rejected",
            "message": str(exc),
        }

    complete_publication(
        container.session_factory,
        publication_id=publication_id,
        status="published",
        github_review_id=result.github_review_id,
        github_review_url=result.html_url,
    )

    return {
        "publicationId": publication_id,
        "status": "published",
        "githubReviewId": result.github_review_id,
        "githubReviewUrl": result.html_url,
    }