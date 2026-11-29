"""GitHub write approval routes.

This stage performs NO GitHub write operations. The endpoints below record an
explicit approval request and its approval, and the execute endpoint always
refuses with 501 until a real, separately-approved write implementation exists.
This preserves the audit trail without pretending writes work.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.core.errors import ConflictError, NotFoundError
from app.core.security import authenticate_request
from app.models.audit import ApprovalEvent
from app.models.enums import ApprovalStatus, AuditAction, GitHubWriteAction, PatchStatus
from app.models.repository import Repository
from app.models.review import ReviewRun
from app.schemas.audit import GitHubWritePreviewOut, GitHubWriteRequestIn
from app.services.audit.service import AuditService

router = APIRouter(tags=["github-writes"])

EXECUTE_REFUSAL_MESSAGE = (
    "GitHub write operations are disabled in this backend stage. No commit, branch, push, "
    "comment, or merge will be performed. The approval record is kept for audit purposes."
)


def _get_approval_for_user(db: Session, user, approval_id: str, container) -> ApprovalEvent:
    approval = db.get(ApprovalEvent, approval_id)
    if approval is None:
        raise NotFoundError(f"GitHub write approval '{approval_id}' not found.")
    review = db.get(ReviewRun, approval.review_run_id)
    assert review is not None
    if review.repository_id not in container.repository_service(db).accessible_repository_ids(user):
        raise NotFoundError(f"GitHub write approval '{approval_id}' not found.")
    return approval


@router.post("/api/patches/{patch_id}/github-writes", response_model=GitHubWritePreviewOut, status_code=201)
def request_github_write(
    patch_id: str,
    payload: GitHubWriteRequestIn,
    request: Request,
    db: Session = Depends(get_db_dep),
) -> GitHubWritePreviewOut:
    auth = authenticate_request(request, db)
    container = request.app.state.container
    patch_service = container.patch_service(db)
    patch = patch_service.get_patch_for_user(auth.user, patch_id)
    review = db.get(ReviewRun, patch.review_run_id)
    repository = db.get(Repository, review.repository_id)

    if patch.status not in (PatchStatus.ACCEPTED.value, PatchStatus.VALIDATED.value):
        raise ConflictError("Only accepted patches may request a GitHub write approval.")
    try:
        action = GitHubWriteAction(payload.action)
    except ValueError as exc:
        raise ConflictError("action must be one of: create_branch, commit_direct, create_pr") from exc

    approval = ApprovalEvent(
        id=f"gw-{patch.id[:8]}-{datetime.now(UTC).strftime('%H%M%S')}",
        patch_id=patch.id,
        review_run_id=review.id,
        repository_id=repository.id,
        action=action.value,
        target_repository=repository.full_name,
        target_branch=payload.target_branch or repository.default_branch,
        commit_message=payload.commit_message or f"Apply CodeSentry patch {patch.id}",
        base_sha=patch.base_sha,
        head_sha=patch.head_sha,
        status=ApprovalStatus.PENDING_APPROVAL.value,
        requested_by=auth.user.email,
        requested_by_user_id=auth.user.id,
        requested_at=datetime.now(UTC),
    )
    db.add(approval)
    db.flush()
    AuditService(db).record(
        review_run_id=review.id,
        actor=auth.user.email,
        actor_id=auth.user.id,
        action=AuditAction.GITHUB_WRITE_REQUESTED,
        details={
            "patchId": patch.id,
            "approvalId": approval.id,
            "action": action.value,
            "targetRepository": approval.target_repository,
            "targetBranch": approval.target_branch,
            "note": "No write performed; execution is disabled in this stage.",
        },
    )
    return GitHubWritePreviewOut.model_validate(approval)


@router.get("/api/github-writes/{approval_id}", response_model=GitHubWritePreviewOut)
def get_github_write(
    approval_id: str, request: Request, db: Session = Depends(get_db_dep)
) -> GitHubWritePreviewOut:
    auth = authenticate_request(request, db)
    approval = _get_approval_for_user(db, auth.user, approval_id, request.app.state.container)
    return GitHubWritePreviewOut.model_validate(approval)


@router.post("/api/github-writes/{approval_id}/approve", response_model=GitHubWritePreviewOut)
def approve_github_write(
    approval_id: str, request: Request, db: Session = Depends(get_db_dep)
) -> GitHubWritePreviewOut:
    auth = authenticate_request(request, db)
    approval = _get_approval_for_user(db, auth.user, approval_id, request.app.state.container)
    if approval.status != ApprovalStatus.PENDING_APPROVAL.value:
        raise ConflictError(f"Approval is already '{approval.status}'.")
    if approval.requested_by_user_id == auth.user.id:
        raise ConflictError("Self-approval is not allowed: the approver must differ from the requester.")
    approval.status = ApprovalStatus.APPROVED.value
    approval.approved_by = auth.user.email
    approval.approved_by_user_id = auth.user.id
    approval.approved_at = datetime.now(UTC)
    db.flush()
    AuditService(db).record(
        review_run_id=approval.review_run_id,
        actor=auth.user.email,
        actor_id=auth.user.id,
        action=AuditAction.GITHUB_WRITE_APPROVED,
        details={"approvalId": approval.id, "patchId": approval.patch_id},
    )
    return GitHubWritePreviewOut.model_validate(approval)


@router.post("/api/github-writes/{approval_id}/execute", status_code=501)
def execute_github_write(approval_id: str, request: Request, db: Session = Depends(get_db_dep)) -> dict:
    auth = authenticate_request(request, db)
    approval = _get_approval_for_user(db, auth.user, approval_id, request.app.state.container)
    AuditService(db).record(
        review_run_id=approval.review_run_id,
        actor=auth.user.email,
        actor_id=auth.user.id,
        action=AuditAction.GITHUB_WRITE_REQUESTED,
        details={
            "approvalId": approval.id,
            "attempted": True,
            "refused": True,
            "reason": "GitHub writes are not implemented in this stage.",
        },
    )
    return {
        "error": {
            "code": "github_write_disabled",
            "message": EXECUTE_REFUSAL_MESSAGE,
            "details": {"approval_id": approval.id, "status": approval.status},
        }
    }
