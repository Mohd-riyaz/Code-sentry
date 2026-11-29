"""FastAPI dependencies: session, auth, container access, pagination."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Query, Request
from sqlalchemy.orm import Session

from app.core.container import Container
from app.core.security import AuthContext, authenticate_request
from app.models.user import User


def get_container_dep(request: Request) -> Container:
    return request.app.state.container


def get_db_dep(request: Request) -> Generator[Session, None, None]:
    container: Container = request.app.state.container
    db: Session = container.session_factory()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def current_auth(request: Request, db: Session = None) -> AuthContext:  # noqa: ANN001
    return authenticate_request(request, db)


def get_current_user(request: Request, db: Session = None) -> User:  # noqa: ANN001
    return authenticate_request(request, db).user


class PaginationParams:
    def __init__(
        self,
        limit: int = Query(default=100, ge=1, le=200, description="Max items to return"),
        offset: int = Query(default=0, ge=0, description="Items to skip"),
    ) -> None:
        self.limit = limit
        self.offset = offset
