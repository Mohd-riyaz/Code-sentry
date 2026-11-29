"""Validation service: run configured checks against an accepted patch.

Rules enforced:
* Only accepted patches may be validated.
* The patch must still apply to the exact recorded revision.
* Verified = True only when every required check actually passed.
* Statuses: passed, failed, skipped, timed-out, not-configured, unavailable.
"""

from __future__ import annotations

import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.models.enums import AuditAction, CheckStatus, PatchStatus, ValidationStatus
from app.models.patch import CheckDefinition, CheckRun, Patch, ValidationRun
from app.models.review import FileSnapshot, ReviewRun
from app.models.user import User
from app.services.audit.service import AuditService
from app.services.patches.diff import ParsedDiff, apply_diff, parse_unified_diff
from app.services.repositories import RepositoryService, new_id
from app.services.validation.sandbox.base import CheckSpec, SandboxRunner


class ValidationService:
    def __init__(
        self,
        db: Session,
        sandbox: SandboxRunner,
        audit: AuditService,
        settings: Settings,
        repositories: RepositoryService,
    ) -> None:
        self.db = db
        self.sandbox = sandbox
        self.audit = audit
        self.settings = settings
        self.repositories = repositories

    # --- lookups -----------------------------------------------------------
    def get_validation_for_user(self, user: User, validation_id: str) -> ValidationRun:
        run = self.db.get(ValidationRun, validation_id)
        if run is None:
            raise NotFoundError(f"Validation run '{validation_id}' not found.")
        review = self.db.get(ReviewRun, run.review_run_id)
        assert review is not None
        if review.repository_id not in self.repositories.accessible_repository_ids(user):
            raise NotFoundError(f"Validation run '{validation_id}' not found.")
        return run

    def list_check_runs(self, validation_run_id: str) -> list[CheckRun]:
        return list(self.db.scalars(select(CheckRun).where(CheckRun.validation_run_id == validation_run_id)))

    def list_checks(self) -> list[CheckDefinition]:
        return list(self.db.scalars(select(CheckDefinition).order_by(CheckDefinition.id)))

    def get_check(self, check_id: str) -> CheckDefinition | None:
        return self.db.get(CheckDefinition, check_id)

    # --- execution ---------------------------------------------------------
    def start_validation(self, user: User, patch_id: str) -> ValidationRun:
        patch = self.db.get(Patch, patch_id)
        if patch is None:
            raise NotFoundError(f"Patch '{patch_id}' not found.")
        review = self.db.get(ReviewRun, patch.review_run_id)
        if review is None or review.repository_id not in self.repositories.accessible_repository_ids(user):
            # Do not leak existence of other users' patches.
            raise NotFoundError(f"Patch '{patch_id}' not found.")

        allowed = (
            PatchStatus.ACCEPTED.value,
            PatchStatus.VALIDATING.value,
            PatchStatus.VALIDATED.value,
            PatchStatus.VALIDATION_FAILED.value,
        )
        if patch.status not in allowed:
            raise ConflictError(
                f"Patch status is '{patch.status}'; only accepted (or previously validated) "
                "patches can be validated."
            )

        existing_running = self.db.scalar(
            select(ValidationRun).where(
                ValidationRun.patch_id == patch.id,
                ValidationRun.status.in_([ValidationStatus.PENDING.value, ValidationStatus.RUNNING.value]),
            )
        )
        if existing_running is not None:
            return existing_running

        # Re-verify applicability against the exact recorded revision before running.
        self._assert_patch_applies(patch)

        run = ValidationRun(
            id=new_id("val"),
            patch_id=patch.id,
            review_run_id=review.id,
            status=ValidationStatus.PENDING.value,
            overall_status="pending",
            runner=self.sandbox.name,
            is_simulated=self.sandbox.is_simulated,
            started_at=datetime.now(UTC),
        )
        self.db.add(run)
        patch.status = PatchStatus.VALIDATING.value
        patch.validation_run_id = run.id
        self.db.flush()

        self.audit.record(
            review_run_id=review.id,
            actor=user.email,
            actor_id=user.id,
            action=AuditAction.VALIDATION_STARTED,
            details={"patchId": patch.id, "validationRunId": run.id, "runner": self.sandbox.name},
        )
        return run

    def _assert_patch_applies(self, patch: Patch) -> None:
        parsed: ParsedDiff = parse_unified_diff(patch.unified_diff)
        for diff_file in parsed.files:
            if diff_file.new_path == "/dev/null":
                continue
            content = self.db.scalar(
                select(FileSnapshot.content).where(
                    FileSnapshot.review_run_id == patch.review_run_id,
                    FileSnapshot.path == diff_file.new_path,
                )
            )
            if content is None:
                raise ValidationError(
                    f"Recorded revision no longer contains '{diff_file.new_path}'; validation refused."
                )
            try:
                apply_diff(content, diff_file)
            except Exception as exc:
                raise ValidationError(f"Patch no longer applies to the recorded revision: {exc}") from exc

    def execute_validation(self, validation_run_id: str) -> ValidationRun:
        """Worker-side execution: apply patch in a temp workspace and run checks."""
        run = self.db.get(ValidationRun, validation_run_id)
        if run is None:
            raise NotFoundError(f"Validation run '{validation_run_id}' not found.")
        if run.status == ValidationStatus.COMPLETED.value:
            return run
        patch = self.db.get(Patch, run.patch_id)
        assert patch is not None
        review = self.db.get(ReviewRun, run.review_run_id)
        assert review is not None

        run.status = ValidationStatus.RUNNING.value
        self.db.flush()

        checks = [c for c in self.list_checks() if c.enabled]
        results: list[CheckRun] = []
        workspace_root = None
        try:
            workspace_root = self._build_workspace(review.id, patch)
            for check in checks:
                spec = CheckSpec(
                    check_id=check.id,
                    name=check.name,
                    command=check.command,
                    category=check.category,
                    timeout_seconds=min(check.timeout_seconds, self.settings.sandbox_timeout_seconds),
                    required=check.required,
                    config=check.config or {},
                    context_key=patch.id,
                )
                result = self.sandbox.run_check(spec, workspace_root)
                results.append(
                    CheckRun(
                        id=new_id("cr"),
                        validation_run_id=run.id,
                        patch_id=patch.id,
                        check_id=check.id,
                        check_name=check.name,
                        status=result.status,
                        duration_ms=result.duration_ms,
                        exit_code=result.exit_code,
                        output=result.output,
                        required=check.required,
                        is_simulated=self.sandbox.is_simulated,
                        failure_reason=result.failure_reason,
                        started_at=datetime.now(UTC),
                        completed_at=datetime.now(UTC),
                    )
                )
        finally:
            if workspace_root is not None:
                self._cleanup_workspace(workspace_root)

        self.db.add_all(results)
        self.db.flush()

        required_results = [r for r in results if r.required]
        run.required_checks_total = len(required_results)
        run.required_checks_passed = sum(1 for r in required_results if r.status == CheckStatus.PASSED.value)
        all_required_passed = bool(required_results) and all(
            r.status == CheckStatus.PASSED.value for r in required_results
        )
        # No successful verification unless every required check actually passed.
        run.verified = all_required_passed and not run.is_simulated

        statuses = [r.status for r in results]
        if CheckStatus.FAILED.value in statuses:
            overall = CheckStatus.FAILED.value
        elif CheckStatus.TIMED_OUT.value in statuses:
            overall = CheckStatus.TIMED_OUT.value
        elif statuses and all(s == CheckStatus.PASSED.value for s in statuses):
            overall = CheckStatus.PASSED.value
        elif statuses and all(
            s
            in (
                CheckStatus.PASSED.value,
                CheckStatus.SKIPPED.value,
                CheckStatus.NOT_CONFIGURED.value,
            )
            for s in statuses
        ):
            overall = CheckStatus.PASSED.value
        elif all(s == CheckStatus.UNAVAILABLE.value for s in statuses):
            overall = CheckStatus.UNAVAILABLE.value
        else:
            overall = CheckStatus.UNAVAILABLE.value

        run.overall_status = overall
        run.status = ValidationStatus.COMPLETED.value
        run.completed_at = datetime.now(UTC)
        run.message = f"{run.required_checks_passed}/{run.required_checks_total} required checks passed" + (
            " (simulated runner — nothing was executed)" if run.is_simulated else ""
        )
        # `validated` reflects the checks themselves; `verified` above is the
        # explicit evidence flag (real, non-simulated execution).
        patch.status = (
            PatchStatus.VALIDATED.value
            if overall == CheckStatus.PASSED.value
            else PatchStatus.VALIDATION_FAILED.value
        )
        self.db.flush()

        self.audit.record(
            review_run_id=run.review_run_id,
            actor="system",
            action=AuditAction.VALIDATION_COMPLETED,
            details={
                "validationRunId": run.id,
                "patchId": patch.id,
                "overallStatus": overall,
                "verified": run.verified,
                "runner": run.runner,
                "requiredPassed": run.required_checks_passed,
                "requiredTotal": run.required_checks_total,
            },
        )
        return run

    # --- workspace helpers -------------------------------------------------
    def _build_workspace(self, review_run_id: str, patch: Patch) -> Path:
        """Materialize the recorded revision plus the patch into a temp dir."""
        root = Path(tempfile.mkdtemp(prefix="codesentry-validate-"))
        snapshots = list(
            self.db.scalars(select(FileSnapshot).where(FileSnapshot.review_run_id == review_run_id))
        )
        for snap in snapshots:
            if snap.content is None:
                continue
            target = root / snap.path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(snap.content, encoding="utf-8")
        parsed = parse_unified_diff(patch.unified_diff)
        for diff_file in parsed.files:
            if diff_file.new_path == "/dev/null":
                continue
            target = root / diff_file.new_path
            content = (root / diff_file.new_path).read_text(encoding="utf-8") if target.exists() else None
            if content is None:
                raise ValidationError(f"Cannot apply patch: '{diff_file.new_path}' missing from workspace.")
            target.write_text(apply_diff(content, diff_file), encoding="utf-8")
        return root

    @staticmethod
    def _cleanup_workspace(root: Path) -> None:
        shutil.rmtree(root, ignore_errors=True)
