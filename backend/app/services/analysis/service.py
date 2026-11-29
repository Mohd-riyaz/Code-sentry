"""Review analysis pipeline: fetch the exact revision, snapshot files, run
static analysis, and persist normalized findings.

Evidence-first rules enforced here:
* The recorded base/head SHA are exactly what the caller requested.
* File snapshots record what was actually reviewed.
* If the analyzer cannot run, analysis_status becomes `unavailable` and the
  review never reports completed success without evidence.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConflictError
from app.models.enums import AnalysisStatus, ReviewStatus
from app.models.repository import PullRequest, Repository
from app.models.review import AiInvocation, FileSnapshot, Finding, ReviewRun
from app.services.analysis.base import AnalysisOutcome, Analyzer, RawFinding
from app.services.github.base import GitHubAdapter, GitHubError, GitHubNotFoundError
from app.services.repositories import new_id

logger = logging.getLogger(__name__)

MAX_CONTEXT_LINES = 6


def _dedupe_key(finding: RawFinding) -> str:
    raw = f"{finding.tool}|{finding.rule_id}|{finding.file_path}|{finding.line_number}|{finding.message}"
    return hashlib.sha1(raw.encode()).hexdigest()[:32]


def _context_lines(content: str | None, line_number: int | None) -> tuple[list[str], list[str], str | None]:
    if content is None or line_number is None or line_number < 1:
        return [], [], None
    lines = content.splitlines()
    if line_number > len(lines):
        return [], [], None
    start = max(0, line_number - 1 - MAX_CONTEXT_LINES)
    before = lines[start : line_number - 1]
    after = lines[line_number : line_number + MAX_CONTEXT_LINES]
    return before, after, lines[line_number - 1]


class AnalysisService:
    def __init__(self, db: Session, github: GitHubAdapter, analyzer: Analyzer, settings: Settings) -> None:
        self.db = db
        self.github = github
        self.analyzer = analyzer
        self.settings = settings

    # --- snapshot the exact revision ---------------------------------------
    def snapshot_files(
        self, review: ReviewRun, repository: Repository, pr: PullRequest
    ) -> list[FileSnapshot]:
        changed = list(self.github.list_pull_request_files(repository.full_name, pr.number))
        snapshots: list[FileSnapshot] = []
        for item in changed:
            content: str | None = None
            truncated = False
            language = None
            if item.path.endswith(".py"):
                language = "python"
            try:
                file_data = self.github.get_file_content(repository.full_name, item.path, review.head_sha)
                content = file_data.content
                truncated = file_data.truncated
            except GitHubNotFoundError:
                content = None  # deleted or missing file: still recorded
            except GitHubError:
                content = None
            if content is not None and len(content.encode()) > self.settings.max_file_snapshot_bytes:
                content = content[: self.settings.max_file_snapshot_bytes]
                truncated = True
            snapshots.append(
                FileSnapshot(
                    id=new_id("snap"),
                    review_run_id=review.id,
                    path=item.path,
                    change_type=item.change_type,
                    additions=item.additions,
                    deletions=item.deletions,
                    diff=item.patch,
                    language=language,
                    blob_sha=item.blob_sha,
                    content=content,
                    content_truncated=truncated,
                    size_bytes=len(content.encode()) if content else 0,
                )
            )
        self.db.add_all(snapshots)
        self.db.flush()
        return snapshots

    # --- run analysis ------------------------------------------------------
    def run_analysis(self, review_run_id: str) -> ReviewRun:
        review = self.db.get(ReviewRun, review_run_id)
        if review is None:
            raise ConflictError(f"Review run '{review_run_id}' does not exist.")
        if review.status not in (ReviewStatus.QUEUED.value, ReviewStatus.RUNNING.value):
            return review

        repository = self.db.get(Repository, review.repository_id)
        pr = self.db.get(PullRequest, review.pull_request_id)
        assert repository is not None and pr is not None

        review.status = ReviewStatus.RUNNING.value
        review.stage = "fetching_files"
        review.progress = 10
        review.started_at = review.started_at or datetime.now(UTC)
        self.db.flush()

        try:
            snapshots = self.snapshot_files(review, repository, pr)
        except GitHubError as exc:
            review.status = ReviewStatus.FAILED.value
            review.analysis_status = AnalysisStatus.FAILED.value
            review.analysis_message = f"Could not fetch the reviewed revision: {exc.message}"
            review.error = exc.message
            review.completed_at = datetime.now(UTC)
            review.progress = 100
            self.db.flush()
            return review

        review.stage = "static_analysis"
        review.progress = 40
        self.db.flush()

        python_files = {
            snap.path: snap.content or "" for snap in snapshots if snap.language == "python" and snap.content
        }
        try:
            outcome: AnalysisOutcome = self.analyzer.analyze_files(python_files)
        except Exception as exc:  # analyzer crashed: report failure, never fake success
            logger.exception("Static analyzer failed for review %s", review.id)
            outcome = AnalysisOutcome(
                status="failed",
                findings=[],
                message=f"Analyzer '{self.analyzer.name}' failed: {exc}"[:500],
                files_requested=len(python_files),
            )
        self.persist_findings(review, outcome)

        review.stage = "finalizing"
        review.progress = 90
        from sqlalchemy import func

        review.findings_count = int(
            self.db.scalar(
                select(func.count()).select_from(Finding).where(Finding.review_run_id == review.id)
            )
            or 0
        )

        if outcome.status == "unavailable":
            review.analysis_status = AnalysisStatus.UNAVAILABLE.value
            review.analysis_message = outcome.message
            review.status = ReviewStatus.COMPLETED.value
            review.error = None
        elif outcome.status == "failed":
            review.analysis_status = AnalysisStatus.FAILED.value
            review.analysis_message = outcome.message
            review.status = ReviewStatus.FAILED.value
            review.error = outcome.message
        elif outcome.status == "partial":
            review.analysis_status = AnalysisStatus.PARTIAL.value
            review.analysis_message = outcome.message
            review.status = ReviewStatus.COMPLETED.value
        else:
            review.analysis_status = AnalysisStatus.COMPLETED.value
            review.analysis_message = outcome.message
            review.status = ReviewStatus.COMPLETED.value

        review.completed_at = datetime.now(UTC)
        review.progress = 100
        review.stage = None
        self.db.flush()
        return review

    # --- persistence -------------------------------------------------------
    def persist_findings(self, review: ReviewRun, outcome: AnalysisOutcome) -> None:
        existing_by_key: dict[str, Finding] = {}
        for finding in self.db.scalars(select(Finding).where(Finding.review_run_id == review.id)):
            existing_by_key[finding.dedupe_key] = finding

        content_by_path: dict[str, str | None] = {}
        for snap in self.db.scalars(select(FileSnapshot).where(FileSnapshot.review_run_id == review.id)):
            content_by_path[snap.path] = snap.content

        seen: set[str] = set()
        for raw in outcome.findings:
            key = _dedupe_key(raw)
            seen.add(key)
            before, after, highlighted = _context_lines(content_by_path.get(raw.file_path), raw.line_number)
            if key in existing_by_key:
                finding = existing_by_key[key]
                finding.severity = raw.severity
                finding.title = raw.message[:200]
                finding.description = raw.message
                finding.code_snippet = raw.snippet
                finding.suggestion = None
            else:
                finding = Finding(
                    id=new_id("finding"),
                    review_run_id=review.id,
                    source="static-analysis",
                    source_tool=raw.tool,
                    severity=raw.severity,
                    title=raw.message[:200],
                    description=raw.message,
                    file_path=raw.file_path,
                    line_number=raw.line_number,
                    column_number=raw.column_number,
                    code_snippet=raw.snippet,
                    suggestion=None,
                    status="open",
                    rule_id=raw.rule_id,
                    rule_description=raw.rule_description,
                    references=list(raw.references),
                    context_before=before,
                    context_after=after,
                    highlighted_line=highlighted,
                    is_ai_generated=False,
                    dedupe_key=key,
                )
                self.db.add(finding)

        # Remove findings no longer present on re-run of the same revision.
        for key, finding in existing_by_key.items():
            if key not in seen:
                self.db.delete(finding)
        self.db.flush()


__all__ = ["AnalysisService", "AiInvocation", "AnalysisStatus"]
