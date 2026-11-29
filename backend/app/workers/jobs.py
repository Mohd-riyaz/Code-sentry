"""Background job entry points.

RQ jobs build their own container from the worker's environment. Inline jobs
reuse the API container (so tests and Redis-free runs share one database
configuration). Each job uses its own DB session and never shares state with
the API process. Failures are recorded on the record itself — a failed job must
never leave a review or validation looking successful.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def execute_review(review_run_id: str, container: Any) -> str:
    from app.db.session import session_scope

    with session_scope(container.session_factory) as db:
        try:
            review = container.analysis_service(db).run_analysis(review_run_id)
        except Exception:
            db.rollback()
            _mark_review_failed(container, review_run_id)
            raise
        logger.info(
            "Review %s finished status=%s analysis=%s",
            review.id,
            review.status,
            review.analysis_status,
        )
        return review.id


def execute_validation(validation_run_id: str, container: Any) -> str:
    from app.db.session import session_scope

    with session_scope(container.session_factory) as db:
        run = container.validation_service(db).execute_validation(validation_run_id)
        logger.info(
            "Validation %s finished overall=%s verified=%s",
            run.id,
            run.overall_status,
            run.verified,
        )
        return run.id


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
    except Exception:  # pragma: no cover - best effort
        logger.exception("Could not mark review %s failed", review_run_id)


def run_review_job(review_run_id: str) -> str:
    from app.core.container import build_worker_container

    container = build_worker_container()
    return execute_review(review_run_id, container)


def run_validation_job(validation_run_id: str) -> str:
    from app.core.container import build_worker_container

    container = build_worker_container()
    return execute_validation(validation_run_id, container)
