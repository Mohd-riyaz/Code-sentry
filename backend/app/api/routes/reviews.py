"""Review run routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_db_dep
from app.core.errors import ValidationError
from app.core.security import authenticate_request
from app.schemas.repository import PullRequestOut
from app.schemas.review import ReviewCreateIn, ReviewRunOut
from app.services.reviews import ReviewService

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


def _serialize_review(review, pr=None) -> ReviewRunOut:
    data = ReviewRunOut.model_validate(review)
    if pr is not None:
        data.pull_request = PullRequestOut.model_validate(pr)
    return data


@router.post("", response_model=ReviewRunOut, status_code=201)
def create_review(
    payload: ReviewCreateIn, request: Request, db: Session = Depends(get_db_dep)
) -> ReviewRunOut:
    auth = authenticate_request(request, db)
    service = ReviewService(db, request.app.state.container)
    review = service.create_review(
        auth.user,
        pull_request_id=payload.pull_request_id,
        base_sha=payload.base_sha,
        head_sha=payload.head_sha,
    )
    pr = review.pull_request
    return _serialize_review(review, pr)


@router.get("", response_model=list[ReviewRunOut])
def list_reviews(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_dep),
    pagination: PaginationParams = Depends(),
    pull_request_id: str | None = Query(default=None, alias="pullRequestId"),
    repository_id: str | None = Query(default=None, alias="repositoryId"),
    status: str | None = Query(default=None),
) -> list[ReviewRunOut]:
    auth = authenticate_request(request, db)
    if status is not None and status not in (
        "queued",
        "running",
        "completed",
        "failed",
        "cancelled",
    ):
        raise ValidationError("Invalid review status filter.")
    service = ReviewService(db, request.app.state.container)
    reviews = service.list_reviews(
        auth.user,
        pull_request_id=pull_request_id,
        repository_id=repository_id,
        status=status,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    response.headers["X-Total-Count"] = str(getattr(service, "_last_total", len(reviews)))
    return [_serialize_review(r) for r in reviews]


@router.get("/{review_id}", response_model=ReviewRunOut)
def get_review(review_id: str, request: Request, db: Session = Depends(get_db_dep)) -> ReviewRunOut:
    auth = authenticate_request(request, db)
    service = ReviewService(db, request.app.state.container)
    review = service.get_review_for_user(auth.user, review_id)
    return _serialize_review(review, review.pull_request)


@router.post("/{review_id}/cancel", response_model=ReviewRunOut)
def cancel_review(review_id: str, request: Request, db: Session = Depends(get_db_dep)) -> ReviewRunOut:
    auth = authenticate_request(request, db)
    service = ReviewService(db, request.app.state.container)
    review = service.cancel_review(auth.user, review_id)
    return _serialize_review(review, review.pull_request)
