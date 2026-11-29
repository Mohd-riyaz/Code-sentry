"""Finding access and status updates with authorization."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError, ValidationError
from app.models.enums import AuditAction, FindingStatus
from app.models.review import FileSnapshot, Finding, ReviewRun
from app.models.user import User
from app.services.audit.service import AuditService
from app.services.repositories import RepositoryService


class FindingService:
    def __init__(self, db: Session, repositories: RepositoryService, audit: AuditService) -> None:
        self.db = db
        self.repositories = repositories
        self.audit = audit

    def _get_finding_for_user(self, user: User, finding_id: str) -> Finding:
        finding = self.db.get(Finding, finding_id)
        if finding is None:
            raise NotFoundError(f"Finding '{finding_id}' not found.")
        review = self.db.get(ReviewRun, finding.review_run_id)
        assert review is not None
        if review.repository_id not in self.repositories.accessible_repository_ids(user):
            raise NotFoundError(f"Finding '{finding_id}' not found.")
        return finding

    def list_findings(
        self,
        user: User,
        review_run_id: str,
        *,
        severity: list[str] | None = None,
        source: list[str] | None = None,
        status: list[str] | None = None,
    ) -> list[Finding]:
        review = self.db.get(ReviewRun, review_run_id)
        if review is None or review.repository_id not in self.repositories.accessible_repository_ids(user):
            raise NotFoundError(f"Review run '{review_run_id}' not found.")
        stmt = select(Finding).where(Finding.review_run_id == review_run_id)
        if severity:
            stmt = stmt.where(Finding.severity.in_(severity))
        if source:
            stmt = stmt.where(Finding.source.in_(source))
        if status:
            stmt = stmt.where(Finding.status.in_(status))
        return list(self.db.scalars(stmt.order_by(Finding.created_at.asc(), Finding.id.asc())))

    def get_finding_detail(self, user: User, finding_id: str) -> tuple[Finding, ReviewRun, str | None]:
        finding = self._get_finding_for_user(user, finding_id)
        review = self.db.get(ReviewRun, finding.review_run_id)
        assert review is not None
        snapshot = self.db.scalar(
            select(FileSnapshot).where(
                FileSnapshot.review_run_id == review.id, FileSnapshot.path == finding.file_path
            )
        )
        return finding, review, snapshot.content if snapshot else None

    def update_status(self, user: User, finding_id: str, status: str) -> Finding:
        finding = self._get_finding_for_user(user, finding_id)
        try:
            parsed = FindingStatus(status)
        except ValueError as exc:
            raise ValidationError(
                f"Invalid finding status '{status}'. Valid values: "
                + ", ".join(s.value for s in FindingStatus)
            ) from exc
        finding.status = parsed.value
        self.db.flush()
        action = (
            AuditAction.FINDING_DISMISSED
            if parsed is FindingStatus.DISMISSED
            else AuditAction.FINDING_ACKNOWLEDGED
        )
        self.audit.record(
            review_run_id=finding.review_run_id,
            actor=user.email,
            actor_id=user.id,
            action=action,
            details={"findingId": finding.id, "status": parsed.value},
        )
        return finding
