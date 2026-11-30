"""Background job entry points.

Each job uses its own database session. Unexpected job failures are recorded
on the corresponding review or validation record when possible.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)


def execute_review(review_run_id: str, container: Any) -> str:
    from app.db.session import session_scope

    try:
        with session_scope(container.session_factory) as db:
            review = container.analysis_service(db).run_analysis(review_run_id)

            logger.info(
                "Review %s finished status=%s analysis=%s",
                review.id,
                review.status,
                review.analysis_status,
            )

            return review.id

    except Exception:
        _mark_review_failed(container, review_run_id)
        raise


def execute_validation(validation_run_id: str, container: Any) -> str:
    from app.db.session import session_scope

    try:
        with session_scope(container.session_factory) as db:
            run = container.validation_service(db).execute_validation(
                validation_run_id
            )

            logger.info(
                "Validation %s finished overall=%s verified=%s",
                run.id,
                run.overall_status,
                run.verified,
            )

            return run.id

    except Exception:
        logger.exception(
            "Validation worker failed for run %s",
            validation_run_id,
        )
        _mark_validation_failed(container, validation_run_id)
        raise


def _mark_review_failed(container: Any, review_run_id: str) -> None:
    from app.db.session import session_scope
    from app.models.enums import AnalysisStatus, ReviewStatus
    from app.models.review import ReviewRun

    try:
        with session_scope(container.session_factory) as db:
            review = db.get(ReviewRun, review_run_id)

            if review is None:
                return

            review.status = ReviewStatus.FAILED.value
            review.analysis_status = AnalysisStatus.FAILED.value
            review.analysis_message = "Review worker failed unexpectedly."
            review.error = review.analysis_message

    except Exception:
        logger.exception(
            "Could not mark review %s failed",
            review_run_id,
        )


def _mark_validation_failed(container: Any, validation_run_id: str) -> None:
    """Record an unexpected worker failure in a new transaction."""
    from app.db.session import session_scope
    from app.models.enums import CheckStatus, PatchStatus, ValidationStatus
    from app.models.patch import Patch, ValidationRun

    try:
        with session_scope(container.session_factory) as db:
            run = db.get(ValidationRun, validation_run_id)

            if run is None:
                logger.error(
                    "Could not find validation %s to mark it failed",
                    validation_run_id,
                )
                return

            # Do not overwrite a run that has already completed.
            if run.status == ValidationStatus.COMPLETED.value:
                return

            run.status = ValidationStatus.FAILED.value
            run.overall_status = CheckStatus.UNAVAILABLE.value
            run.verified = False
            run.completed_at = datetime.now(UTC)
            run.message = (
                "Validation could not complete because the worker failed. "
                "No successful verification was recorded."
            )

            patch = db.get(Patch, run.patch_id)

            # Avoid overwriting a patch that now points to a newer run.
            if patch is not None and patch.validation_run_id == run.id:
                patch.status = PatchStatus.VALIDATION_FAILED.value

    except Exception:
        logger.exception(
            "Could not mark validation %s failed",
            validation_run_id,
        )


def run_review_job(review_run_id: str) -> str:
    from app.core.container import build_worker_container

    container = build_worker_container()
    return execute_review(review_run_id, container)


def run_validation_job(validation_run_id: str) -> str:
    from app.core.container import build_worker_container

    container = build_worker_container()
    return execute_validation(validation_run_id, container)