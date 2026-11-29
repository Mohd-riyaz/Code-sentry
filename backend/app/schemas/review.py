"""Review run and finding schemas (frontend `ReviewRun`, `Finding`, `FindingDetail`)."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.base import APIModel
from app.schemas.repository import PullRequestOut


class ReviewRunOut(APIModel):
    id: str
    pull_request_id: str
    pull_request: PullRequestOut | None = None
    repository_id: str
    pr_number: int
    status: str
    analysis_status: str
    analysis_message: str | None = None
    progress: int = 0
    stage: str | None = None
    error: str | None = None
    base_sha: str
    head_sha: str
    triggered_by: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    findings_count: int = 0
    patches_accepted: int = 0
    patches_rejected: int = 0
    created_at: datetime
    updated_at: datetime


class ReviewCreateIn(APIModel):
    pull_request_id: str
    base_sha: str | None = None
    head_sha: str | None = None


class FindingEvidence(APIModel):
    rule_id: str | None = None
    rule_description: str | None = None
    references: list[str] = Field(default_factory=list)


class FindingContext(APIModel):
    before_lines: list[str] = Field(default_factory=list)
    after_lines: list[str] = Field(default_factory=list)
    highlighted_line: str = ""


class FindingOut(APIModel):
    id: str
    review_run_id: str
    source: str
    source_tool: str
    severity: str
    title: str
    description: str
    file_path: str
    line_number: int | None = None
    column_number: int | None = None
    code_snippet: str | None = None
    suggestion: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    is_ai_generated: bool = False


class FindingDetailOut(FindingOut):
    context: FindingContext | None = None
    evidence: FindingEvidence | None = None
    ai_explanation: str | None = None
    review_run: ReviewRunOut | None = None


class FindingStatusIn(APIModel):
    status: str


class ExplanationOut(APIModel):
    finding_id: str
    explanation: str
    provider: str
    model: str
    generated_at: datetime
    is_ai_generated: bool = True
    disclaimer: str = "AI-generated explanation. It may be wrong; verify against the code before acting."
