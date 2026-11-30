"""Validation service for accepted patches.

Real GitHub reviews prepare a workspace from an archive of the recorded head
commit. Mock reviews use their recorded file snapshots.

Verification remains disabled until complete-revision validation and an
appropriately isolated execution environment are implemented and tested.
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
from app.models.repository import Repository
from app.models.review import FileSnapshot, ReviewRun
from app.models.user import User
from app.services.audit.service import AuditService
from app.services.patches.diff import (
    ParsedDiff,
    apply_diff,
    parse_unified_diff,
    validate_paths,
)
from app.services.repositories import RepositoryService, new_id
from app.services.validation.sandbox.base import CheckSpec, SandboxRunner
from app.services.validation.workspace import prepare_patched_workspace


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

    def get_validation_for_user(
        self, user: User, validation_id: str
    ) -> ValidationRun:
        run = self.db.get(ValidationRun, validation_id)

        if run is None:
            raise NotFoundError(f"Validation run '{validation_id}' not found.")

        review = self.db.get(ReviewRun, run.review_run_id)
        assert review is not None

        if review.repository_id not in self.repositories.accessible_repository_ids(user):
            raise NotFoundError(f"Validation run '{validation_id}' not found.")

        return run

    def list_check_runs(self, validation_run_id: str) -> list[CheckRun]:
        return list(
            self.db.scalars(
                select(CheckRun).where(
                    CheckRun.validation_run_id == validation_run_id
                )
            )
        )

    def list_checks(self) -> list[CheckDefinition]:
        return list(
            self.db.scalars(
                select(CheckDefinition).order_by(CheckDefinition.id)
            )
        )

    def get_check(self, check_id: str) -> CheckDefinition | None:
        return self.db.get(CheckDefinition, check_id)

    # --- execution ---------------------------------------------------------

    def start_validation(self, user: User, patch_id: str) -> ValidationRun:
        patch = self.db.get(Patch, patch_id)

        if patch is None:
            raise NotFoundError(f"Patch '{patch_id}' not found.")

        review = self.db.get(ReviewRun, patch.review_run_id)

        if (
            review is None
            or review.repository_id
            not in self.repositories.accessible_repository_ids(user)
        ):
            # Do not disclose another user's patch.
            raise NotFoundError(f"Patch '{patch_id}' not found.")

        allowed = (
            PatchStatus.ACCEPTED.value,
            PatchStatus.VALIDATING.value,
            PatchStatus.VALIDATED.value,
            PatchStatus.VALIDATION_FAILED.value,
        )

        if patch.status not in allowed:
            raise ConflictError(
                f"Patch status is '{patch.status}'; only accepted "
                "(or previously validated) patches can be validated."
            )

        existing_running = self.db.scalar(
            select(ValidationRun).where(
                ValidationRun.patch_id == patch.id,
                ValidationRun.status.in_(
                    [
                        ValidationStatus.PENDING.value,
                        ValidationStatus.RUNNING.value,
                    ]
                ),
            )
        )

        if existing_running is not None:
            return existing_running

        # Check applicability against the recorded snapshots.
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
            details={
                "patchId": patch.id,
                "validationRunId": run.id,
                "runner": self.sandbox.name,
            },
        )

        return run

    def _assert_patch_applies(self, patch: Patch) -> None:
        parsed: ParsedDiff = parse_unified_diff(patch.unified_diff)

        paths = [
            path
            for diff_file in parsed.files
            for path in (diff_file.old_path, diff_file.new_path)
        ]
        validate_paths(paths)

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
                    f"Recorded snapshot does not contain "
                    f"'{diff_file.new_path}'; validation refused."
                )

            try:
                apply_diff(content, diff_file)
            except Exception as exc:
                raise ValidationError(
                    f"Patch does not apply to the recorded snapshot: {exc}"
                ) from exc

    def execute_validation(self, validation_run_id: str) -> ValidationRun:
        """Prepare a temporary workspace and run configured checks."""
        run = self.db.get(ValidationRun, validation_run_id)

        if run is None:
            raise NotFoundError(
                f"Validation run '{validation_run_id}' not found."
            )

        if run.status == ValidationStatus.COMPLETED.value:
            return run

        patch = self.db.get(Patch, run.patch_id)
        assert patch is not None

        review = self.db.get(ReviewRun, run.review_run_id)
        assert review is not None

                # Record the runner actually used by the worker. It may differ from
        # the API process that created the validation request.
        run.runner = self.sandbox.name
        run.is_simulated = self.sandbox.is_simulated
        run.status = ValidationStatus.RUNNING.value
        self.db.flush()

        checks = [check for check in self.list_checks() if check.enabled]
        results: list[CheckRun] = []
        workspace_root: Path | None = None

        try:
            workspace_root = self._build_workspace(review.id, patch)

            for check in checks:
                spec = CheckSpec(
                    check_id=check.id,
                    name=check.name,
                    command=check.command,
                    category=check.category,
                    timeout_seconds=min(
                        check.timeout_seconds,
                        self.settings.sandbox_timeout_seconds,
                    ),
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

        required_results = [result for result in results if result.required]

        run.required_checks_total = len(required_results)
        run.required_checks_passed = sum(
            1
            for result in required_results
            if result.status == CheckStatus.PASSED.value
        )

        all_required_passed = bool(required_results) and all(
            result.status == CheckStatus.PASSED.value
            for result in required_results
        )

        # Keep verification disabled until real isolation and the integrated
        # validation workflow have been implemented and tested.
        run.verified = False

        statuses = [result.status for result in results]

        if CheckStatus.FAILED.value in statuses:
            overall = CheckStatus.FAILED.value

        elif CheckStatus.TIMED_OUT.value in statuses:
            overall = CheckStatus.TIMED_OUT.value

        elif all_required_passed and statuses and all(
            status
            in (
                CheckStatus.PASSED.value,
                CheckStatus.SKIPPED.value,
                CheckStatus.NOT_CONFIGURED.value,
            )
            for status in statuses
        ):
            overall = CheckStatus.PASSED.value

        else:
            overall = CheckStatus.UNAVAILABLE.value

        run.overall_status = overall
        run.status = ValidationStatus.COMPLETED.value
        run.completed_at = datetime.now(UTC)

        run.message = (
            f"{run.required_checks_passed}/"
            f"{run.required_checks_total} required checks passed"
        )

        if run.is_simulated:
            run.message += " (simulated runner — nothing was executed)"

        if run.verified:
            patch.status = PatchStatus.VALIDATED.value
        elif overall in (
            CheckStatus.FAILED.value,
            CheckStatus.TIMED_OUT.value,
        ):
            patch.status = PatchStatus.VALIDATION_FAILED.value
        else:
            # Passed but unverified, simulated, or unavailable:
            # keep the patch accepted without claiming verification.
            patch.status = PatchStatus.ACCEPTED.value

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
        """Prepare a patched workspace for the recorded review.

        Real GitHub reviews use an archive at the recorded head SHA.
        Mock reviews retain the snapshot workspace for demo tests.
        """
        review = self.db.get(ReviewRun, review_run_id)

        if review is None:
            raise NotFoundError(
                f"Review run '{review_run_id}' not found."
            )

        repository = self.db.get(Repository, review.repository_id)

        if repository is None:
            raise NotFoundError(
                "Repository for the review was not found."
            )

        if not self.repositories.github.is_mock:
            return prepare_patched_workspace(
                github=self.repositories.github,
                repository_name=repository.full_name,
                commit_sha=review.head_sha,
                unified_diff=patch.unified_diff,
            )

        root = Path(tempfile.mkdtemp(prefix="codesentry-validate-"))

        try:
            snapshots = list(
                self.db.scalars(
                    select(FileSnapshot).where(
                        FileSnapshot.review_run_id == review_run_id
                    )
                )
            )

            snapshot_paths = [
                snapshot.path
                for snapshot in snapshots
                if snapshot.content is not None
            ]
            validate_paths(snapshot_paths)

            for snapshot in snapshots:
                if snapshot.content is None:
                    continue

                target = root / snapshot.path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    snapshot.content,
                    encoding="utf-8",
                )

            parsed = parse_unified_diff(patch.unified_diff)

            patch_paths = [
                path
                for diff_file in parsed.files
                for path in (diff_file.old_path, diff_file.new_path)
            ]
            validate_paths(patch_paths)

            for diff_file in parsed.files:
                if diff_file.new_path == "/dev/null":
                    continue

                target = root / diff_file.new_path

                content = (
                    target.read_text(encoding="utf-8")
                    if target.exists()
                    else None
                )

                if content is None:
                    raise ValidationError(
                        f"Cannot apply patch: "
                        f"'{diff_file.new_path}' missing from workspace."
                    )

                target.write_text(
                    apply_diff(content, diff_file),
                    encoding="utf-8",
                )

            return root

        except Exception:
            self._cleanup_workspace(root)
            raise

    @staticmethod
    def _cleanup_workspace(root: Path) -> None:
        shutil.rmtree(root, ignore_errors=True)