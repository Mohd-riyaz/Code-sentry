"""Validation, check catalog, and audit routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_db_dep
from app.core.security import authenticate_request
from app.models.patch import CheckDefinition
from app.schemas.audit import AuditEventOut
from app.schemas.patch import CheckOut, ValidationRunOut
from app.services.validation.service import ValidationService

router = APIRouter(tags=["validations"])


@router.get("/api/validations/{validation_id}", response_model=ValidationRunOut)
def get_validation(
    validation_id: str, request: Request, db: Session = Depends(get_db_dep)
) -> ValidationRunOut:
    auth = authenticate_request(request, db)
    service: ValidationService = request.app.state.container.validation_service(db)
    run = service.get_validation_for_user(auth.user, validation_id)
    return _serialize(run, db)


@router.get("/api/validations/{validation_id}/check-runs", response_model=list)
def list_check_runs(validation_id: str, request: Request, db: Session = Depends(get_db_dep)) -> list:
    from app.schemas.patch import CheckRunOut

    auth = authenticate_request(request, db)
    service: ValidationService = request.app.state.container.validation_service(db)
    run = service.get_validation_for_user(auth.user, validation_id)
    runs = service.list_check_runs(run.id)
    checks = {c.id: c for c in service.list_checks()}
    out = []
    for check_run in runs:
        item = CheckRunOut.model_validate(check_run)
        check = checks.get(check_run.check_id)
        if check:
            item.check = CheckOut.model_validate(check)
        out.append(item)
    return out


@router.get("/api/checks", response_model=list[CheckOut])
def list_checks(request: Request, db: Session = Depends(get_db_dep)) -> list[CheckOut]:
    authenticate_request(request, db)
    service: ValidationService = request.app.state.container.validation_service(db)
    return [CheckOut.model_validate(c) for c in service.list_checks()]


@router.get("/api/checks/{check_id}", response_model=CheckOut)
def get_check(check_id: str, request: Request, db: Session = Depends(get_db_dep)) -> CheckOut:
    from app.core.errors import NotFoundError

    authenticate_request(request, db)
    service: ValidationService = request.app.state.container.validation_service(db)
    check = service.get_check(check_id)
    if check is None:
        raise NotFoundError(f"Check '{check_id}' not found.")
    return CheckOut.model_validate(check)


def _serialize(run, db: Session) -> ValidationRunOut:
    from app.models.patch import CheckRun
    from app.schemas.patch import CheckRunOut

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


audit_router = APIRouter(tags=["audit"])


@audit_router.get("/api/reviews/{review_id}/audit-events", response_model=list[AuditEventOut])
def list_audit_events(
    review_id: str,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_dep),
    pagination: PaginationParams = Depends(),
) -> list[AuditEventOut]:
    auth = authenticate_request(request, db)
    container = request.app.state.container
    review_service = container.review_service(db)
    review_service.get_review_for_user(auth.user, review_id)  # authorization
    events = container.audit_service(db).list_events(review_id)
    window = events[pagination.offset : pagination.offset + pagination.limit]
    response.headers["X-Total-Count"] = str(len(events))
    return [
        AuditEventOut(
            id=e.id,
            review_run_id=e.review_run_id,
            actor=e.actor,
            action=e.action,
            details=e.details or {},
            timestamp=e.created_at,
        )
        for e in window
    ]
