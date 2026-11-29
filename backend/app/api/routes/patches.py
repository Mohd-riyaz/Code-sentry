"""Patch routes: creation, retrieval, decision, validation trigger, checks."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.core.security import authenticate_request
from app.models.patch import CheckDefinition, CheckRun, ValidationRun
from app.schemas.patch import (
    CheckOut,
    CheckRunOut,
    PatchCreateIn,
    PatchDecisionIn,
    PatchOut,
    ValidationRunOut,
)
from app.services.patches.service import PatchService
from app.services.validation.service import ValidationService

router = APIRouter(tags=["patches"])


def _services(request: Request, db: Session) -> tuple[PatchService, ValidationService]:
    container = request.app.state.container
    return container.patch_service(db), container.validation_service(db)


@router.post("/api/reviews/{review_id}/patches", response_model=PatchOut, status_code=201)
def create_patch_for_review(
    review_id: str,
    payload: PatchCreateIn,
    request: Request,
    db: Session = Depends(get_db_dep),
) -> PatchOut:
    auth = authenticate_request(request, db)
    patch_service, _ = _services(request, db)
    if not payload.finding_id:
        from app.core.errors import ValidationError

        raise ValidationError("findingId is required in the request body.")
    # Verify the finding belongs to this review (authorization included).
    finding = patch_service.get_finding_for_user(auth.user, payload.finding_id)
    if finding.review_run_id != review_id:
        from app.core.errors import NotFoundError

        raise NotFoundError(f"Finding '{payload.finding_id}' does not belong to review '{review_id}'.")
    patch = patch_service.create_patch(
        auth.user, finding_id=payload.finding_id, instruction=payload.instruction
    )
    return PatchOut.model_validate(patch)


@router.post("/api/findings/{finding_id}/patches", response_model=PatchOut, status_code=201)
def create_patch_for_finding(
    finding_id: str,
    payload: PatchCreateIn | None = None,
    request: Request = None,  # type: ignore[assignment]
    db: Session = Depends(get_db_dep),
) -> PatchOut:
    auth = authenticate_request(request, db)
    patch_service, _ = _services(request, db)
    instruction = payload.instruction if payload else None
    patch = patch_service.create_patch(auth.user, finding_id=finding_id, instruction=instruction)
    return PatchOut.model_validate(patch)


@router.get("/api/findings/{finding_id}/patches", response_model=list[PatchOut])
def list_patches_for_finding(
    finding_id: str, request: Request, db: Session = Depends(get_db_dep)
) -> list[PatchOut]:
    auth = authenticate_request(request, db)
    patch_service, _ = _services(request, db)
    patches = patch_service.list_patches_for_finding(auth.user, finding_id)
    return [PatchOut.model_validate(p) for p in patches]


@router.get("/api/patches/{patch_id}", response_model=PatchOut)
def get_patch(patch_id: str, request: Request, db: Session = Depends(get_db_dep)) -> PatchOut:
    auth = authenticate_request(request, db)
    patch_service, _ = _services(request, db)
    patch = patch_service.get_patch_for_user(auth.user, patch_id)
    return PatchOut.model_validate(patch)


@router.post("/api/patches/{patch_id}/decision", response_model=PatchOut)
def decide_patch(
    patch_id: str,
    payload: PatchDecisionIn,
    request: Request,
    db: Session = Depends(get_db_dep),
) -> PatchOut:
    auth = authenticate_request(request, db)
    patch_service, _ = _services(request, db)
    patch = patch_service.decide(auth.user, patch_id, payload.decision, payload.reason)
    return PatchOut.model_validate(patch)


@router.post("/api/patches/{patch_id}/validation", response_model=ValidationRunOut, status_code=202)
def start_validation(patch_id: str, request: Request, db: Session = Depends(get_db_dep)) -> ValidationRunOut:
    auth = authenticate_request(request, db)
    _, validation_service = _services(request, db)
    run = validation_service.start_validation(auth.user, patch_id)
    # Persist before enqueueing so the worker/inline job sees the row.
    db.commit()
    try:
        if run.status == "pending":
            request.app.state.container.queue.enqueue_validation(run.id)
    except Exception:
        import logging

        logging.getLogger(__name__).exception("Enqueueing validation %s failed", run.id)
        from app.core.errors import ServiceUnavailableError

        raise ServiceUnavailableError(
            "Background work queue is unavailable; validation could not be scheduled. "
            "Check that Redis and the worker are running."
        ) from None
    # Inline execution happens in its own session; refresh to return real state.
    db.refresh(run)
    return _serialize_validation(run, db)


@router.get("/api/patches/{patch_id}/validation", response_model=ValidationRunOut | None)
def get_patch_validation(
    patch_id: str, request: Request, db: Session = Depends(get_db_dep)
) -> ValidationRunOut | None:
    auth = authenticate_request(request, db)
    patch_service, validation_service = _services(request, db)
    patch = patch_service.get_patch_for_user(auth.user, patch_id)
    run = db.scalar(
        select(ValidationRun)
        .where(ValidationRun.patch_id == patch.id)
        .order_by(ValidationRun.created_at.desc())
    )
    if run is None:
        return None
    return _serialize_validation(run, db)


@router.get("/api/patches/{patch_id}/checks", response_model=list[CheckRunOut])
def get_patch_checks(patch_id: str, request: Request, db: Session = Depends(get_db_dep)) -> list[CheckRunOut]:
    auth = authenticate_request(request, db)
    patch_service, validation_service = _services(request, db)
    patch = patch_service.get_patch_for_user(auth.user, patch_id)
    runs = db.scalars(select(CheckRun).where(CheckRun.patch_id == patch.id)).all()
    checks = {c.id: c for c in validation_service.list_checks()}
    out = []
    for run in runs:
        item = CheckRunOut.model_validate(run)
        check = checks.get(run.check_id)
        if check:
            item.check = CheckOut.model_validate(check)
        out.append(item)
    return out


def _serialize_validation(run: ValidationRun, db: Session) -> ValidationRunOut:
    data = ValidationRunOut.model_validate(run)
    runs = db.scalars(select(CheckRun).where(CheckRun.validation_run_id == run.id)).all()
    checks = {c.id: c for c in db.scalars(select(CheckDefinition)).all()}
    items = []
    for check_run in runs:
        item = CheckRunOut.model_validate(check_run)
        check = checks.get(check_run.check_id)
        if check:
            item.check = CheckOut.model_validate(check)
        items.append(item)
    data.check_runs = items
    return data
