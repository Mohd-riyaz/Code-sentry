"""Audit, GitHub write approval, user preference, and session schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.base import APIModel


class AuditEventOut(APIModel):
    id: str
    review_run_id: str
    actor: str
    action: str
    details: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime


class GitHubWritePreviewOut(APIModel):
    id: str
    patch_id: str
    patch: object | None = None
    repository_id: str
    base_sha: str
    head_sha: str
    target_repository: str
    target_branch: str
    commit_message: str
    action: str
    status: str
    requested_by: str
    requested_at: datetime
    approved_by: str | None = None
    approved_at: datetime | None = None
    executed_at: datetime | None = None
    # Explicit limitation marker: no GitHub writes are performed in this stage.
    write_disabled: bool = True


class GitHubWriteRequestIn(APIModel):
    action: str = "create_pr"
    target_branch: str | None = None
    commit_message: str | None = None


class UserOut(APIModel):
    id: str
    email: str
    display_name: str
    github_login: str | None = None
    is_demo_user: bool = False


class NotificationsPrefs(APIModel):
    review_complete: bool = True
    validation_complete: bool = True


class UserPreferencesOut(APIModel):
    theme: str = "dark"
    demo_mode: bool = True
    notifications: NotificationsPrefs = Field(default_factory=NotificationsPrefs)


class UserPreferencesIn(APIModel):
    theme: str | None = None
    demo_mode: bool | None = None
    notifications: NotificationsPrefs | None = None


class SessionStateOut(APIModel):
    current_review_run_id: str | None = None
    accepted_patch_ids: list[str] = Field(default_factory=list)
    rejected_patch_ids: list[str] = Field(default_factory=list)
    dismissed_finding_ids: list[str] = Field(default_factory=list)
    demo_mode: bool = True


class SessionStateIn(APIModel):
    current_review_run_id: str | None = None
    accepted_patch_ids: list[str] | None = None
    rejected_patch_ids: list[str] | None = None
    dismissed_finding_ids: list[str] | None = None
    demo_mode: bool | None = None


class AuthConfigOut(APIModel):
    auth_mode: str
    is_demo: bool
    demo_notice: str | None = None
    capabilities: dict[str, Any] = Field(default_factory=dict)
