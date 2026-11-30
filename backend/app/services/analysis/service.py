"""Review analysis pipeline for recorded pull request revisions.

The pipeline snapshots changed files, runs static analysis, and requests AI
review suggestions when a provider is configured. AI suggestions are labeled
and are not posted to GitHub by this service.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import ConflictError
from app.models.enums import AnalysisStatus, ReviewStatus
from app.models.repository import PullRequest, Repository
from app.models.review import AiInvocation, FileSnapshot, Finding, ReviewRun
from app.services.ai.base import LLMError, LLMProvider
from app.services.ai.pr_review import generate_pr_review
from app.services.analysis.base import AnalysisOutcome, Analyzer, RawFinding
from app.services.github.base import (
    GitHubAdapter,
    GitHubError,
    GitHubNotFoundError,
)
from app.services.repositories import new_id


logger = logging.getLogger(__name__)

MAX_CONTEXT_LINES = 6


def _dedupe_key(finding: RawFinding) -> str:
    raw = (
        f"{finding.tool}|{finding.rule_id}|{finding.file_path}|"
        f"{finding.line_number}|{finding.message}"
    )
    return hashlib.sha1(raw.encode()).hexdigest()[:32]


def _context_lines(
    content: str | None,
    line_number: int | None,
) -> tuple[list[str], list[str], str | None]:
    """Return bounded lines surrounding a finding."""
    if content is None or line_number is None or line_number < 1:
        return [], [], None

    lines = content.splitlines()

    if line_number > len(lines):
        return [], [], None

    start = max(0, line_number - 1 - MAX_CONTEXT_LINES)
    before = lines[start : line_number - 1]
    after = lines[line_number : line_number + MAX_CONTEXT_LINES]
    highlighted = lines[line_number - 1]

    return before, after, highlighted


class AnalysisService:
    def __init__(
        self,
        db: Session,
        github: GitHubAdapter,
        analyzer: Analyzer,
        settings: Settings,
        ai_provider: LLMProvider | None = None,
    ) -> None:
        self.db = db
        self.github = github
        self.analyzer = analyzer
        self.settings = settings
        self.ai_provider = ai_provider

    def snapshot_files(
        self,
        review: ReviewRun,
        repository: Repository,
        pr: PullRequest,
    ) -> list[FileSnapshot]:
        """Record changed files and content at the review's recorded head SHA."""
        current_pr = self.github.get_pull_request(
            repository.full_name,
            pr.number,
        )

        if (
            current_pr.base_sha != review.base_sha
            or current_pr.head_sha != review.head_sha
        ):
            raise GitHubError(
                "The pull request revision changed after this review "
                "was started. Start a new review."
            )
        changed = self.github.list_revision_files(
            repository.full_name,
            review.base_sha,
            review.head_sha,
        )
        snapshots: list[FileSnapshot] = []

        for item in changed:
            content: str | None = None
            truncated = False
            language = "python" if item.path.endswith(".py") else None

            try:
                file_data = self.github.get_file_content(
                    repository.full_name,
                    item.path,
                    review.head_sha,
                )
                content = file_data.content
                truncated = file_data.truncated

            except GitHubNotFoundError:
                # Deleted or missing files remain recorded without content.
                content = None

            except GitHubError:
                # The missing content must not be treated as reviewed.
                content = None

            if (
                content is not None
                and len(content.encode("utf-8"))
                > self.settings.max_file_snapshot_bytes
            ):
                # Truncate by bytes without keeping an invalid UTF-8 sequence.
                content = (
                    content.encode("utf-8")[
                        : self.settings.max_file_snapshot_bytes
                    ]
                    .decode("utf-8", errors="ignore")
                )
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
                    size_bytes=len(content.encode("utf-8")) if content else 0,
                )
            )
            current_pr = self.github.get_pull_request(
            repository.full_name,
            pr.number,
        )

        if (
            current_pr.base_sha != review.base_sha
            or current_pr.head_sha != review.head_sha
        ):
            raise GitHubError(
                "The pull request revision changed while files were "
                "being collected. Start a new review."
            )
        self.db.add_all(snapshots)
        self.db.flush()

        return snapshots

    def run_analysis(self, review_run_id: str) -> ReviewRun:
        """Run static analysis and AI review for a queued review."""
        review = self.db.get(ReviewRun, review_run_id)

        if review is None:
            raise ConflictError(
                f"Review run '{review_run_id}' does not exist."
            )

        if review.status not in (
            ReviewStatus.QUEUED.value,
            ReviewStatus.RUNNING.value,
        ):
            return review

        repository = self.db.get(Repository, review.repository_id)
        pr = self.db.get(PullRequest, review.pull_request_id)

        assert repository is not None
        assert pr is not None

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
            review.analysis_message = (
                f"Could not fetch the reviewed revision: {exc.message}"
            )
            review.error = exc.message
            review.completed_at = datetime.now(UTC)
            review.progress = 100
            review.stage = None
            self.db.flush()
            return review

        review.stage = "static_analysis"
        review.progress = 40
        self.db.flush()

        python_files = {
            snapshot.path: snapshot.content
            for snapshot in snapshots
            if snapshot.language == "python" and snapshot.content
        }

        try:
            outcome: AnalysisOutcome = self.analyzer.analyze_files(
                python_files
            )

        except Exception as exc:
            logger.exception(
                "Static analyzer failed for review %s",
                review.id,
            )
            outcome = AnalysisOutcome(
                status="failed",
                findings=[],
                message=f"Analyzer '{self.analyzer.name}' failed: {exc}"[:500],
                files_requested=len(python_files),
            )

        self.persist_findings(review, outcome)

        review.stage = "ai_review"
        review.progress = 70
        self.db.flush()

        ai_error = self.run_ai_review(review, snapshots)

        review.stage = "finalizing"
        review.progress = 90

        review.findings_count = int(
            self.db.scalar(
                select(func.count())
                .select_from(Finding)
                .where(Finding.review_run_id == review.id)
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
            review.error = None

        else:
            review.analysis_status = AnalysisStatus.COMPLETED.value
            review.analysis_message = outcome.message
            review.status = ReviewStatus.COMPLETED.value
            review.error = None

        if ai_error:
            static_message = outcome.message or (
                f"Static analysis status: {outcome.status}."
            )
            review.analysis_message = (
                f"{static_message} AI review unavailable: {ai_error}"
            )

            if outcome.status not in ("failed", "unavailable"):
                review.analysis_status = AnalysisStatus.PARTIAL.value

        review.completed_at = datetime.now(UTC)
        review.progress = 100
        review.stage = None
        self.db.flush()

        return review

    def run_ai_review(
        self,
        review: ReviewRun,
        snapshots: list[FileSnapshot],
    ) -> str | None:
        """Generate AI findings from the recorded snapshots.

        Returns an error message when AI review cannot complete. Static
        findings remain available when the AI provider fails.
        """
        if self.ai_provider is None:
            return "No AI provider is configured."

        try:
            suggestions = generate_pr_review(
                self.ai_provider,
                snapshots,
            )

        except LLMError as exc:
            logger.warning(
                "AI review unavailable for review %s: %s",
                review.id,
                type(exc).__name__,
            )
            return "The AI provider could not complete the review."

        content_by_path = {
            snapshot.path: snapshot.content
            for snapshot in snapshots
        }

        existing_keys = set(
            self.db.scalars(
                select(Finding.dedupe_key).where(
                    Finding.review_run_id == review.id,
                    Finding.source == "ai-suggestion",
                )
            )
        )

        for suggestion in suggestions:
            raw_key = (
                f"ai|{suggestion.file_path}|{suggestion.line_number}|"
                f"{suggestion.title}"
            )
            key = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

            if key in existing_keys:
                continue

            before, after, highlighted = _context_lines(
                content_by_path.get(suggestion.file_path),
                suggestion.line_number,
            )

            self.db.add(
                Finding(
                    id=new_id("finding"),
                    review_run_id=review.id,
                    source="ai-suggestion",
                    source_tool=self.ai_provider.name,
                    severity=suggestion.severity,
                    title=suggestion.title,
                    description=suggestion.description,
                    file_path=suggestion.file_path,
                    line_number=suggestion.line_number,
                    suggestion=suggestion.suggestion,
                    status="open",
                    references=[],
                    context_before=before,
                    context_after=after,
                    highlighted_line=highlighted,
                    is_ai_generated=True,
                    dedupe_key=key,
                )
            )

            existing_keys.add(key)

        self.db.flush()

        if self.ai_provider.name == "mock":
            return (
                "The AI provider is simulated; "
                "no real AI review was performed."
            )

        return None

    def persist_findings(
        self,
        review: ReviewRun,
        outcome: AnalysisOutcome,
    ) -> None:
        """Persist static findings without deleting AI suggestions."""
        existing_by_key: dict[str, Finding] = {}

        for finding in self.db.scalars(
            select(Finding).where(
                Finding.review_run_id == review.id,
                Finding.source == "static-analysis",
            )
        ):
            existing_by_key[finding.dedupe_key] = finding

        content_by_path: dict[str, str | None] = {}

        for snapshot in self.db.scalars(
            select(FileSnapshot).where(
                FileSnapshot.review_run_id == review.id
            )
        ):
            content_by_path[snapshot.path] = snapshot.content

        seen: set[str] = set()

        for raw in outcome.findings:
            key = _dedupe_key(raw)
            seen.add(key)

            before, after, highlighted = _context_lines(
                content_by_path.get(raw.file_path),
                raw.line_number,
            )

            if key in existing_by_key:
                finding = existing_by_key[key]
                finding.severity = raw.severity
                finding.title = raw.message[:200]
                finding.description = raw.message
                finding.code_snippet = raw.snippet
                finding.suggestion = None

            else:
                self.db.add(
                    Finding(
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
                )

        for key, finding in existing_by_key.items():
            if key not in seen:
                self.db.delete(finding)

        self.db.flush()


__all__ = ["AnalysisService", "AiInvocation", "AnalysisStatus"]