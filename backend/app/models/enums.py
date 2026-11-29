"""String-valued enums. Values mirror the frontend domain types exactly."""

from __future__ import annotations

from enum import StrEnum


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class FindingSource(StrEnum):
    STATIC_ANALYSIS = "static-analysis"
    AI_SUGGESTION = "ai-suggestion"


class FindingStatus(StrEnum):
    OPEN = "open"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class PatchStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    VALIDATING = "validating"
    VALIDATED = "validated"
    VALIDATION_FAILED = "validation-failed"


class CheckStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMED_OUT = "timed-out"
    NOT_CONFIGURED = "not-configured"
    UNAVAILABLE = "unavailable"


class ReviewStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AnalysisStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"
    UNAVAILABLE = "unavailable"


class PullRequestState(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
    MERGED = "merged"


class Visibility(StrEnum):
    PUBLIC = "public"
    PRIVATE = "private"


class CheckCategory(StrEnum):
    LINT = "lint"
    TEST = "test"
    BUILD = "build"
    SECURITY = "security"
    CUSTOM = "custom"


class ValidationStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ApprovalStatus(StrEnum):
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"


class GitHubWriteAction(StrEnum):
    CREATE_BRANCH = "create_branch"
    COMMIT_DIRECT = "commit_direct"
    CREATE_PR = "create_pr"


class AuditAction(StrEnum):
    REVIEW_STARTED = "review_started"
    FINDING_ACKNOWLEDGED = "finding_acknowledged"
    FINDING_DISMISSED = "finding_dismissed"
    PATCH_REQUESTED = "patch_requested"
    PATCH_GENERATED = "patch_generated"
    PATCH_ACCEPTED = "patch_accepted"
    PATCH_REJECTED = "patch_rejected"
    VALIDATION_STARTED = "validation_started"
    VALIDATION_COMPLETED = "validation_completed"
    GITHUB_WRITE_REQUESTED = "github_write_requested"
    GITHUB_WRITE_APPROVED = "github_write_approved"
    GITHUB_WRITE_EXECUTED = "github_write_executed"
