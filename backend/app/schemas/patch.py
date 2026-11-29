"""Patch, decision, and validation schemas (frontend `Patch`, `Check`, `CheckRun`, `ValidationRun`)."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.base import APIModel
from app.schemas.review import FindingOut


class PatchOut(APIModel):
    id: str
    finding_id: str
    finding: FindingOut | None = None
    review_run_id: str
    version: int
    revision: int
    unified_diff: str
    status: str
    decided_by: str | None = None
    decided_at: datetime | None = None
    decision_reason: str | None = None
    validation_run_id: str | None = None
    base_sha: str
    head_sha: str
    files: list[str] = Field(default_factory=list)
    additions: int = 0
    deletions: int = 0
    applicable: bool = True
    applicability_error: str | None = None
    generator: str = "ai"
    instruction: str | None = None
    created_by: str
    created_at: datetime
    updated_at: datetime


class PatchCreateIn(APIModel):
    finding_id: str | None = None
    instruction: str | None = None


class PatchDecisionIn(APIModel):
    decision: str  # accept | reject
    reason: str | None = None


class CheckOut(APIModel):
    id: str
    name: str
    description: str
    category: str
    enabled: bool
    required: bool = True


class CheckRunOut(APIModel):
    id: str
    patch_id: str
    patch: PatchOut | None = None
    check_id: str
    check: CheckOut | None = None
    status: str
    duration_ms: int | None = None
    exit_code: int | None = None
    output: str | None = None
    required: bool = True
    is_simulated: bool = True
    failure_reason: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ValidationRunOut(APIModel):
    id: str
    patch_id: str
    patch: PatchOut | None = None
    status: str
    overall_status: str
    runner: str
    is_simulated: bool = True
    message: str | None = None
    verified: bool = False
    required_checks_total: int = 0
    required_checks_passed: int = 0
    check_runs: list[CheckRunOut] = Field(default_factory=list)
    started_at: datetime | None = None
    completed_at: datetime | None = None
