"""Review run lifecycle service."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ServiceUnavailableError, ValidationError
from app.models.enums import AnalysisStatus, AuditAction, ReviewStatus
from app.models.review import ReviewRun
from app.models.user import User
from app.services.repositories import new_id

logger = logging.getLogger(__name__)


class ReviewService:
    def __init__(self, db: Session, container) -> None:
        self.db = db
        self.container = container
        self.repositories = container.repository_service(db)
        self.audit = container.audit_service(db)
        self.queue = container.queue

    def get_review_for_user(self, user: User, review_id: str) -> ReviewRun:
        review = self.db.get(ReviewRun, review_id)
        if review is None or review.repository_id not in self.repositories.accessible_repository_ids(user):
            raise NotFoundError(f"Review run '{review_id}' not found.")
        return review

    def list_reviews(
        self,
        user: User,
        *,
        pull_request_id: str | None = None,
        repository_id: str | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ReviewRun]:
        accessible = self.repositories.accessible_repository_ids(user)
        if not accessible:
            return []
        stmt = select(ReviewRun).where(ReviewRun.repository_id.in_(accessible))
        if pull_request_id:
            stmt = stmt.where(ReviewRun.pull_request_id == pull_request_id)
        if repository_id:
            stmt = stmt.where(ReviewRun.repository_id == repository_id)
        if status:
            stmt = stmt.where(ReviewRun.status == status)
        total = int(self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
        rows = list(self.db.scalars(stmt.order_by(ReviewRun.created_at.desc()).offset(offset).limit(limit)))
        self._last_total = total
        return rows

    def create_review(
        self,
        user: User,
        *,
        pull_request_id: str,
        base_sha: str | None = None,
        head_sha: str | None = None,
    ) -> ReviewRun:
        repository, pr = self.repositories.get_pull_request_for_user(user, pull_request_id)
        base = (base_sha or pr.base_sha).strip().lower()
        head = (head_sha or pr.head_sha).strip().lower()
        if not base or not head:
            raise ValidationError("Both base SHA and head SHA are required to start a review.")
        if len(base) < 7 or len(head) < 7 or not all(c in "0123456789abcdef" for c in base + head):
            raise ValidationError("SHAs must be hexadecimal commit identifiers (at least 7 characters).")

        review = ReviewRun(
            id=new_id("review"),
            repository_id=repository.id,
            pull_request_id=pr.id,
            pr_number=pr.number,
            base_sha=base,
            head_sha=head,
            status=ReviewStatus.QUEUED.value,
            analysis_status=AnalysisStatus.PENDING.value,
            triggered_by=user.email,
        )
        self.db.add(review)
        self.db.flush()
        self.audit.record(
            review_run_id=review.id,
            actor=user.email,
            actor_id=user.id,
            action=AuditAction.REVIEW_STARTED,
            details={
                "pullRequestId": pr.id,
                "prNumber": pr.number,
                "repository": repository.full_name,
                "baseSha": base,
                "headSha": head,
                "trigger": "manual",
            },
        )
        # Persist before enqueueing so a background worker (or an inline job in
        # tests) can see the row in its own session.
        self.db.commit()
        try:
            self.queue.enqueue_review(review.id)
        except Exception as exc:  # queue unavailable: fail safely, never fake progress
            logger.exception("Enqueueing review %s failed", review.id)
            review.status = ReviewStatus.FAILED.value
            review.error = f"Could not enqueue review work: {exc}"
            self.db.flush()
            raise ServiceUnavailableError(
                "Background work queue is unavailable; the review was recorded as failed. "
                "Check that Redis and the worker are running."
            ) from exc
        # With an inline queue the job has already run in its own session;
        # refresh so callers see the real final state.
        self.db.refresh(review)
        return review

    def cancel_review(self, user: User, review_id: str) -> ReviewRun:
        review = self.get_review_for_user(user, review_id)
        if review.status in (
            ReviewStatus.COMPLETED.value,
            ReviewStatus.FAILED.value,
            ReviewStatus.CANCELLED.value,
        ):
            raise ConflictError(f"Review run is already {review.status} and cannot be cancelled.")
        review.status = ReviewStatus.CANCELLED.value
        review.completed_at = datetime.now(UTC)
        self.db.flush()
        return review

    def count_for_pull_request(self, pull_request_id: str) -> int:
        return int(
            self.db.scalar(
                select(func.count())
                .select_from(ReviewRun)
                .where(ReviewRun.pull_request_id == pull_request_id)
            )
            or 0
        )
