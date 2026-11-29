"""Repository and pull-request routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import PaginationParams, get_db_dep
from app.core.security import authenticate_request
from app.schemas.repository import (
    ChangedFileOut,
    PullRequestDetailOut,
    PullRequestOut,
    RepositoryOut,
)
from app.services.github.base import GitHubError
from app.services.repositories import RepositoryService

router = APIRouter(tags=["repositories"])


def _sync_repos(service: RepositoryService, user) -> None:
    """Refresh from the adapter on list so demo data appears without manual sync."""
    try:
        service.sync_repositories(user)
    except GitHubError:
        raise


@router.get("/api/repositories", response_model=list[RepositoryOut])
def list_repositories(
    request: Request,
    response: Response,
    db: Session = Depends(get_db_dep),
    pagination: PaginationParams = Depends(),
    sync: bool = Query(default=True, description="Refresh repositories from the GitHub adapter first"),
) -> list[RepositoryOut]:
    auth = authenticate_request(request, db)
    service = RepositoryService(db, request.app.state.container.github)
    if sync:
        _sync_repos(service, auth.user)
    repositories = service.list_repositories(auth.user)
    window = repositories[pagination.offset : pagination.offset + pagination.limit]
    response.headers["X-Total-Count"] = str(len(repositories))
    return [RepositoryOut.model_validate(r) for r in window]


@router.get("/api/repositories/{repository_id}", response_model=RepositoryOut)
def get_repository(repository_id: str, request: Request, db: Session = Depends(get_db_dep)) -> RepositoryOut:
    auth = authenticate_request(request, db)
    service = RepositoryService(db, request.app.state.container.github)
    repository = service.get_repository_for_user(auth.user, repository_id)
    return RepositoryOut.model_validate(repository)


@router.post("/api/repositories/sync", response_model=list[RepositoryOut])
def sync_repositories(request: Request, db: Session = Depends(get_db_dep)) -> list[RepositoryOut]:
    auth = authenticate_request(request, db)
    service = RepositoryService(db, request.app.state.container.github)
    synced = service.sync_repositories(auth.user)
    return [RepositoryOut.model_validate(r) for r in synced]


@router.get("/api/repositories/{repository_id}/pull-requests", response_model=list[PullRequestOut])
def list_pull_requests(
    repository_id: str,
    request: Request,
    response: Response,
    db: Session = Depends(get_db_dep),
    pagination: PaginationParams = Depends(),
    sync: bool = Query(default=True, description="Refresh pull requests from the GitHub adapter first"),
) -> list[PullRequestOut]:
    auth = authenticate_request(request, db)
    service = RepositoryService(db, request.app.state.container.github)
    repository = service.get_repository_for_user(auth.user, repository_id)
    if sync:
        try:
            service.sync_pull_requests(repository)
        except GitHubError:
            # Fall back to the cached rows; the upstream error is surfaced by
            # the explicit sync endpoint.
            pass
    prs = service.list_pull_requests(auth.user, repository_id)
    window = prs[pagination.offset : pagination.offset + pagination.limit]
    response.headers["X-Total-Count"] = str(len(prs))
    return [PullRequestOut.model_validate(pr) for pr in window]


@router.get(
    "/api/repositories/{repository_id}/pull-requests/{pr_number}",
    response_model=PullRequestDetailOut,
)
def get_pull_request_by_number(
    repository_id: str,
    pr_number: int,
    request: Request,
    db: Session = Depends(get_db_dep),
) -> PullRequestDetailOut:
    auth = authenticate_request(request, db)
    service = RepositoryService(db, request.app.state.container.github)
    repository, pr = service.get_pull_request_by_number(auth.user, repository_id, pr_number)
    files = []
    try:
        for item in request.app.state.container.github.list_pull_request_files(
            repository.full_name, pr.number
        ):
            files.append(
                ChangedFileOut(
                    path=item.path,
                    change_type=item.change_type,
                    additions=item.additions,
                    deletions=item.deletions,
                    patch=item.patch,
                    blob_sha=item.blob_sha,
                )
            )
    except GitHubError:
        files = []
    detail = PullRequestDetailOut.model_validate(pr, from_attributes=True)
    detail.changed_files = files
    return detail


@router.get("/api/pull-requests/{pull_request_id}", response_model=PullRequestOut)
def get_pull_request_by_id(
    pull_request_id: str, request: Request, db: Session = Depends(get_db_dep)
) -> PullRequestOut:
    auth = authenticate_request(request, db)
    service = RepositoryService(db, request.app.state.container.github)
    _, pr = service.get_pull_request_for_user(auth.user, pull_request_id)
    return PullRequestOut.model_validate(pr)
