"""Finding routes: list, detail, status update, AI explanation."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_db_dep
from app.core.security import authenticate_request
from app.schemas.review import (
    FindingContext,
    FindingDetailOut,
    FindingEvidence,
    FindingOut,
    FindingStatusIn,
)
from app.services.findings import FindingService
from app.services.repositories import RepositoryService

router = APIRouter(tags=["findings"])


def _serialize_finding(finding) -> FindingOut:
    return FindingOut.model_validate(finding)


def _serialize_detail(finding, review, file_content: str | None) -> FindingDetailOut:
    detail = FindingDetailOut.model_validate(finding)
    detail.context = FindingContext(
        before_lines=finding.context_before or [],
        after_lines=finding.context_after or [],
        highlighted_line=finding.highlighted_line or "",
    )
    detail.evidence = FindingEvidence(
        rule_id=finding.rule_id,
        rule_description=finding.rule_description,
        references=finding.references or [],
    )
    detail.ai_explanation = finding.ai_explanation
    return detail


@router.get("/api/reviews/{review_id}/findings", response_model=list[FindingOut])
def list_findings(
    review_id: str,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_dep),
    pagination: PaginationParams = Depends(),
    severity: list[str] | None = Query(default=None),
    source: list[str] | None = Query(default=None),
    status: list[str] | None = Query(default=None),
) -> list[FindingOut]:
    auth = authenticate_request(request, db)
    service = FindingService(
        db,
        RepositoryService(db, request.app.state.container.github),
        request.app.state.container.audit_service(db),
    )
    findings = service.list_findings(auth.user, review_id, severity=severity, source=source, status=status)
    window = findings[pagination.offset : pagination.offset + pagination.limit]
    response.headers["X-Total-Count"] = str(len(findings))
    return [_serialize_finding(f) for f in window]


@router.get("/api/findings/{finding_id}", response_model=FindingDetailOut)
def get_finding(finding_id: str, request: Request, db: Session = Depends(get_db_dep)) -> FindingDetailOut:
    auth = authenticate_request(request, db)
    container = request.app.state.container
    service = FindingService(db, RepositoryService(db, container.github), container.audit_service(db))
    finding, review, _content = service.get_finding_detail(auth.user, finding_id)
    return _serialize_detail(finding, review, _content)


@router.patch("/api/findings/{finding_id}", response_model=FindingOut)
def update_finding_status(
    finding_id: str,
    payload: FindingStatusIn,
    request: Request,
    db: Session = Depends(get_db_dep),
) -> FindingOut:
    auth = authenticate_request(request, db)
    container = request.app.state.container
    service = FindingService(db, RepositoryService(db, container.github), container.audit_service(db))
    finding = service.update_status(auth.user, finding_id, payload.status)
    return _serialize_finding(finding)


@router.post("/api/findings/{finding_id}/explanation")
def explain_finding(finding_id: str, request: Request, db: Session = Depends(get_db_dep)) -> dict:
    auth = authenticate_request(request, db)
    container = request.app.state.container
    service = FindingService(db, RepositoryService(db, container.github), container.audit_service(db))
    finding, _review, file_content = service.get_finding_detail(auth.user, finding_id)
    explanation = container.ai_service(db).explain_finding(finding, file_content)
    provider = container.ai_provider
    return {
        "findingId": finding.id,
        "explanation": explanation,
        "provider": provider.name if provider else "disabled",
        "model": getattr(provider, "model", "n/a"),
        "generatedAt": datetime.now(UTC).isoformat(),
        "isAiGenerated": True,
        "disclaimer": (
            "AI-generated explanation. It may be wrong; verify against the code before acting on it."
        ),
    }
