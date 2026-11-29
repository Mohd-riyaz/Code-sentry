"""Patch management: generation, validation, versioning, and decisions.

Rules enforced:
* Patches are versioned per finding (version increments on each proposal).
* The exact unified diff, the review, and the source revision are stored.
* Path traversal, malformed diffs, oversized patches, and patches that do not
  apply cleanly to the recorded revision are rejected.
* Accepting a patch permits validation ONLY — no GitHub write of any kind.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError, PayloadTooLargeError, ValidationError
from app.models.enums import AuditAction, PatchStatus
from app.models.patch import Patch
from app.models.review import FileSnapshot, Finding, ReviewRun
from app.models.user import User
from app.services.ai.service import AIService, PatchProposal
from app.services.audit.service import AuditService
from app.services.patches.diff import (
    ParsedDiff,
    apply_diff,
    diff_stats,
    parse_unified_diff,
    validate_paths,
)
from app.services.repositories import RepositoryService, new_id


class PatchService:
    def __init__(
        self,
        db: Session,
        ai: AIService,
        audit: AuditService,
        settings: Settings,
        repositories: RepositoryService,
    ) -> None:
        self.db = db
        self.ai = ai
        self.audit = audit
        self.settings = settings
        self.repositories = repositories

    # --- lookups -----------------------------------------------------------
    def get_patch_for_user(self, user: User, patch_id: str) -> Patch:
        patch = self.db.get(Patch, patch_id)
        if patch is None:
            raise NotFoundError(f"Patch '{patch_id}' not found.")
        review = self.db.get(ReviewRun, patch.review_run_id)
        if review is None or review.repository_id not in self.repositories.accessible_repository_ids(user):
            raise NotFoundError(f"Patch '{patch_id}' not found.")
        return patch

    def list_patches_for_finding(self, user: User, finding_id: str) -> list[Patch]:
        finding = self._get_finding_for_user(user, finding_id)
        return list(
            self.db.scalars(
                select(Patch).where(Patch.finding_id == finding.id).order_by(Patch.version.desc())
            )
        )

    def get_finding_for_user(self, user: User, finding_id: str) -> Finding:
        return self._get_finding_for_user(user, finding_id)

    def _get_finding_for_user(self, user: User, finding_id: str) -> Finding:
        finding = self.db.get(Finding, finding_id)
        if finding is None:
            raise NotFoundError(f"Finding '{finding_id}' not found.")
        review = self.db.get(ReviewRun, finding.review_run_id)
        assert review is not None
        if review.repository_id not in self.repositories.accessible_repository_ids(user):
            raise NotFoundError(f"Finding '{finding_id}' not found.")
        return finding

    def _file_content(self, review_run_id: str, path: str) -> str | None:
        snapshot = self.db.scalar(
            select(FileSnapshot).where(FileSnapshot.review_run_id == review_run_id, FileSnapshot.path == path)
        )
        return snapshot.content if snapshot else None

    def _snapshot_paths(self, review_run_id: str) -> set[str]:
        return set(
            self.db.scalars(
                select(FileSnapshot.path).where(FileSnapshot.review_run_id == review_run_id)
            ).all()
        )

    # --- generation --------------------------------------------------------
    def create_patch(
        self,
        user: User,
        *,
        finding_id: str,
        instruction: str | None = None,
    ) -> Patch:
        finding = self._get_finding_for_user(user, finding_id)
        review = self.db.get(ReviewRun, finding.review_run_id)
        assert review is not None

        self.audit.record(
            review_run_id=review.id,
            actor=user.email,
            actor_id=user.id,
            action=AuditAction.PATCH_REQUESTED,
            details={"findingId": finding.id, "instruction": instruction},
        )

        file_content = self._file_content(review.id, finding.file_path)
        proposal: PatchProposal = self.ai.propose_patch(finding, file_content, instruction)

        patch = self._persist_patch(
            user=user,
            finding=finding,
            review=review,
            proposal=proposal,
            instruction=instruction,
            generator=self.ai.provider.name if self.ai.provider else "mock",
        )
        return patch

    def _persist_patch(
        self,
        *,
        user: User,
        finding: Finding,
        review: ReviewRun,
        proposal: PatchProposal,
        instruction: str | None,
        generator: str,
    ) -> Patch:
        diff_text = proposal.unified_diff
        if len(diff_text.encode()) > self.settings.max_patch_bytes:
            raise PayloadTooLargeError(
                f"Patch exceeds the maximum size of {self.settings.max_patch_bytes} bytes."
            )
        parsed: ParsedDiff = parse_unified_diff(diff_text)
        paths = parsed.file_paths
        if len(paths) > self.settings.max_patch_files:
            raise ValidationError(
                f"Patch touches {len(paths)} files; the maximum is {self.settings.max_patch_files}."
            )
        validate_paths(paths, allowed=self._snapshot_paths(review.id))
        # Applicability against the exact recorded revision.
        applicability_error: str | None = None
        for diff_file in parsed.files:
            if diff_file.new_path == "/dev/null":
                continue
            content = self._file_content(review.id, diff_file.new_path)
            if content is None:
                applicability_error = f"File '{diff_file.new_path}' is not present in the recorded revision."
                break
            try:
                apply_diff(content, diff_file)
            except ValidationError as exc:
                applicability_error = exc.message
                break

        version = (
            int(self.db.scalar(select(func.max(Patch.version)).where(Patch.finding_id == finding.id)) or 0)
            + 1
        )
        additions, deletions = diff_stats(diff_text)
        patch = Patch(
            id=new_id("patch"),
            finding_id=finding.id,
            review_run_id=review.id,
            base_sha=review.base_sha,
            head_sha=review.head_sha,
            version=version,
            revision=1,
            unified_diff=diff_text,
            status=PatchStatus.PENDING.value,
            created_by=user.id,
            generator=generator,
            instruction=instruction,
            files=paths,
            additions=additions,
            deletions=deletions,
            applicable=applicability_error is None,
            applicability_error=applicability_error,
        )
        self.db.add(patch)
        self.db.flush()
        self.audit.record(
            review_run_id=review.id,
            actor="system",
            action=AuditAction.PATCH_GENERATED,
            details={
                "findingId": finding.id,
                "patchId": patch.id,
                "version": version,
                "generator": generator,
                "files": paths,
                "applicable": patch.applicable,
                "aiGenerated": True,
            },
        )
        return patch

    # --- decisions ---------------------------------------------------------
    def decide(self, user: User, patch_id: str, decision: str, reason: str | None = None) -> Patch:
        patch = self.get_patch_for_user(user, patch_id)
        if decision not in ("accept", "reject"):
            raise ValidationError("Decision must be 'accept' or 'reject'.")
        if patch.status not in (PatchStatus.PENDING.value,):
            raise ConflictError(
                f"Patch is already '{patch.status}'; only pending patches can be accepted or rejected."
            )
        if not patch.applicable:
            raise ValidationError(
                f"Patch cannot be accepted: it does not apply to the recorded revision "
                f"({patch.applicability_error})."
            )

        patch.status = PatchStatus.ACCEPTED.value if decision == "accept" else PatchStatus.REJECTED.value
        patch.decided_by = user.email
        patch.decided_by_user_id = user.id
        patch.decided_at = datetime.now(UTC)
        patch.decision_reason = reason
        self.db.flush()

        review = self.db.get(ReviewRun, patch.review_run_id)
        assert review is not None
        if decision == "accept":
            review.patches_accepted = (review.patches_accepted or 0) + 1
        else:
            review.patches_rejected = (review.patches_rejected or 0) + 1

        self.audit.record(
            review_run_id=patch.review_run_id,
            actor=user.email,
            actor_id=user.id,
            action=AuditAction.PATCH_ACCEPTED if decision == "accept" else AuditAction.PATCH_REJECTED,
            details={
                "patchId": patch.id,
                "version": patch.version,
                "reason": reason,
                # Explicit evidence that no GitHub write occurred.
                "githubWritePerformed": False,
            },
        )
        return patch
