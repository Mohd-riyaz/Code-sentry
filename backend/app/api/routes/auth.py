"""Auth config, current user, preferences, and session state."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.core.container import Container
from app.core.security import authenticate_request
from app.models.user import User
from app.schemas.audit import (
    AuthConfigOut,
    NotificationsPrefs,
    SessionStateIn,
    SessionStateOut,
    UserOut,
    UserPreferencesIn,
    UserPreferencesOut,
)
from app.services.users import UserService

router = APIRouter(tags=["auth"])


def _container(request: Request) -> Container:
    return request.app.state.container


@router.get("/api/auth/config", response_model=AuthConfigOut)
def auth_config(request: Request) -> AuthConfigOut:
    container = _container(request)
    settings = container.settings
    capabilities = container.capability_report()
    return AuthConfigOut(
        auth_mode=settings.auth_mode,
        is_demo=settings.auth_mode == "demo",
        demo_notice=(
            "Development/demo authentication only: every caller is a seeded demo user. "
            "This mode is NOT production-ready and must not be used with real repositories."
            if settings.auth_mode == "demo"
            else None
        ),
        capabilities=capabilities,
    )


@router.get("/api/me", response_model=UserOut)
def me(request: Request, db: Session = Depends(get_db_dep)) -> UserOut:
    auth = authenticate_request(request, db)
    return UserOut.model_validate(auth.user)


@router.get("/api/me/preferences", response_model=UserPreferencesOut)
def get_preferences(request: Request, db: Session = Depends(get_db_dep)) -> UserPreferencesOut:
    auth = authenticate_request(request, db)
    prefs = UserService(db).ensure_preferences(auth.user)
    return UserPreferencesOut(
        theme=prefs.theme,
        demo_mode=prefs.demo_mode,
        notifications=NotificationsPrefs(
            review_complete=prefs.notify_review_complete,
            validation_complete=prefs.notify_validation_complete,
        ),
    )


@router.patch("/api/me/preferences", response_model=UserPreferencesOut)
def update_preferences(
    payload: UserPreferencesIn, request: Request, db: Session = Depends(get_db_dep)
) -> UserPreferencesOut:
    auth = authenticate_request(request, db)
    service = UserService(db)
    prefs = service.ensure_preferences(auth.user)
    if payload.theme is not None:
        if payload.theme not in ("dark", "light", "system"):
            from app.core.errors import ValidationError

            raise ValidationError("theme must be one of: dark, light, system")
        prefs.theme = payload.theme
    if payload.demo_mode is not None:
        prefs.demo_mode = payload.demo_mode
    if payload.notifications is not None:
        prefs.notify_review_complete = payload.notifications.review_complete
        prefs.notify_validation_complete = payload.notifications.validation_complete
    db.flush()
    return UserPreferencesOut(
        theme=prefs.theme,
        demo_mode=prefs.demo_mode,
        notifications=NotificationsPrefs(
            review_complete=prefs.notify_review_complete,
            validation_complete=prefs.notify_validation_complete,
        ),
    )


@router.get("/api/me/session", response_model=SessionStateOut)
def get_session_state(request: Request, db: Session = Depends(get_db_dep)) -> SessionStateOut:
    auth = authenticate_request(request, db)
    state = UserService(db).ensure_session(auth.user)
    return SessionStateOut(
        current_review_run_id=state.current_review_run_id,
        accepted_patch_ids=state.accepted_patch_ids or [],
        rejected_patch_ids=state.rejected_patch_ids or [],
        dismissed_finding_ids=state.dismissed_finding_ids or [],
        demo_mode=state.demo_mode,
    )


@router.patch("/api/me/session", response_model=SessionStateOut)
def update_session_state(
    payload: SessionStateIn, request: Request, db: Session = Depends(get_db_dep)
) -> SessionStateOut:
    auth = authenticate_request(request, db)
    state = UserService(db).ensure_session(auth.user)
    if payload.current_review_run_id is not None:
        state.current_review_run_id = payload.current_review_run_id
    if payload.accepted_patch_ids is not None:
        state.accepted_patch_ids = payload.accepted_patch_ids
    if payload.rejected_patch_ids is not None:
        state.rejected_patch_ids = payload.rejected_patch_ids
    if payload.dismissed_finding_ids is not None:
        state.dismissed_finding_ids = payload.dismissed_finding_ids
    if payload.demo_mode is not None:
        state.demo_mode = payload.demo_mode
    db.flush()
    return SessionStateOut(
        current_review_run_id=state.current_review_run_id,
        accepted_patch_ids=state.accepted_patch_ids or [],
        rejected_patch_ids=state.rejected_patch_ids or [],
        dismissed_finding_ids=state.dismissed_finding_ids or [],
        demo_mode=state.demo_mode,
    )


__all__ = ["router", "User"]
