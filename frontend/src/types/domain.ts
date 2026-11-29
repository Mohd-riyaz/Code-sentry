/**
 * Core domain types for CodeSentry.
 * These are designed to be shared with a future FastAPI backend.
 */

export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'
export type FindingSource = 'static-analysis' | 'ai-suggestion'
export type FindingStatus = 'open' | 'acknowledged' | 'resolved' | 'dismissed'

export type PatchStatus =
  | 'pending'
  | 'accepted'
  | 'rejected'
  | 'validating'
  | 'validated'
  | 'validation-failed'

export type CheckStatus =
  | 'passed'
  | 'failed'
  | 'skipped'
  | 'timed-out'
  | 'not-configured'
  | 'unavailable'

export type ReviewStatus =
  | 'queued'
  | 'running'
  | 'completed'
  | 'failed'
  | 'cancelled'

export type RepositoryVisibility = 'public' | 'private'

export interface Repository {
  id: string
  name: string
  fullName: string
  owner: string
  description: string | null
  visibility: RepositoryVisibility
  defaultBranch: string
  url: string
  createdAt: string
  updatedAt: string
}

export interface PullRequest {
  id: string
  number: number
  title: string
  description: string | null
  baseBranch: string
  headBranch: string
  baseSha: string
  headSha: string
  author: string
  authorAvatar: string
  state: 'open' | 'closed' | 'merged'
  draft: boolean
  url: string
  createdAt: string
  updatedAt: string
  repositoryId: string
  repository?: Repository
}

export interface ReviewRun {
  id: string
  pullRequestId: string
  pullRequest?: PullRequest
  status: ReviewStatus
  baseSha: string
  headSha: string
  triggeredBy: string
  startedAt: string | null
  completedAt: string | null
  findingsCount: number
  patchesAccepted: number
  patchesRejected: number
}

export interface Finding {
  id: string
  reviewRunId: string
  source: FindingSource
  sourceTool: string
  severity: Severity
  title: string
  description: string
  filePath: string
  lineNumber: number | null
  columnNumber: number | null
  codeSnippet: string | null
  suggestion: string | null
  status: FindingStatus
  createdAt: string
  updatedAt: string
}

export interface FindingDetail extends Finding {
  context: {
    beforeLines: string[]
    afterLines: string[]
    highlightedLine: string
  }
  evidence: {
    ruleId: string | null
    ruleDescription: string | null
    references: string[]
  }
  aiExplanation: string | null
}

export interface Patch {
  id: string
  findingId: string
  finding?: Finding
  version: number
  revision: number
  unifiedDiff: string
  status: PatchStatus
  decidedBy: string | null
  decidedAt: string | null
  validationRunId: string | null
  createdAt: string
  updatedAt: string
}

export interface Check {
  id: string
  name: string
  description: string
  category: 'lint' | 'test' | 'build' | 'security' | 'custom'
  enabled: boolean
}

export interface CheckRun {
  id: string
  patchId: string
  patch?: Patch
  checkId: string
  check?: Check
  status: CheckStatus
  durationMs: number | null
  output: string | null
  startedAt: string | null
  completedAt: string | null
}

export interface ValidationRun {
  id: string
  patchId: string
  patch?: Patch
  status: 'pending' | 'running' | 'completed' | 'failed'
  overallStatus: CheckStatus
  checkRuns: CheckRun[]
  startedAt: string | null
  completedAt: string | null
}

export interface AuditEvent {
  id: string
  reviewRunId: string
  actor: string
  action:
    | 'review_started'
    | 'finding_acknowledged'
    | 'finding_dismissed'
    | 'patch_requested'
    | 'patch_generated'
    | 'patch_accepted'
    | 'patch_rejected'
    | 'validation_started'
    | 'validation_completed'
    | 'github_write_requested'
    | 'github_write_approved'
    | 'github_write_executed'
  details: Record<string, unknown>
  timestamp: string
}

export interface GitHubWritePreview {
  id: string
  patchId: string
  patch?: Patch
  targetRepository: string
  targetBranch: string
  commitMessage: string
  action: 'create_branch' | 'commit_direct' | 'create_pr'
  status: 'pending_approval' | 'approved' | 'executed' | 'rejected'
  requestedBy: string
  requestedAt: string
  approvedBy: string | null
  approvedAt: string | null
}

export interface UserPreferences {
  theme: 'dark' | 'light' | 'system'
  demoMode: boolean
  notifications: {
    reviewComplete: boolean
    validationComplete: boolean
  }
}

export interface SessionState {
  currentReviewRunId: string | null
  acceptedPatchIds: string[]
  rejectedPatchIds: string[]
  dismissedFindingIds: string[]
  demoMode: boolean
}

export const SEVERITY_ORDER: Record<Severity, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
  info: 4,
}

export const SEVERITY_LABELS: Record<Severity, string> = {
  critical: 'Critical',
  high: 'High',
  medium: 'Medium',
  low: 'Low',
  info: 'Info',
}

export const SEVERITY_COLORS: Record<Severity, string> = {
  critical: 'text-error',
  high: 'text-error',
  medium: 'text-warning',
  low: 'text-info',
  info: 'text-text-muted',
}

export const SEVERITY_BG_COLORS: Record<Severity, string> = {
  critical: 'bg-error-bg',
  high: 'bg-error-bg',
  medium: 'bg-warning-bg',
  low: 'bg-info-bg',
  info: 'bg-bg-hover',
}

export const CHECK_STATUS_LABELS: Record<CheckStatus, string> = {
  passed: 'Passed',
  failed: 'Failed',
  skipped: 'Skipped',
  'timed-out': 'Timed Out',
  'not-configured': 'Not Configured',
  unavailable: 'Unavailable',
}

export const CHECK_STATUS_COLORS: Record<CheckStatus, string> = {
  passed: 'text-success',
  failed: 'text-error',
  skipped: 'text-text-dim',
  'timed-out': 'text-warning',
  'not-configured': 'text-text-dim',
  unavailable: 'text-text-dim',
}

export const CHECK_STATUS_BG_COLORS: Record<CheckStatus, string> = {
  passed: 'bg-success-bg',
  failed: 'bg-error-bg',
  skipped: 'bg-bg-hover',
  'timed-out': 'bg-warning-bg',
  'not-configured': 'bg-bg-hover',
  unavailable: 'bg-bg-hover',
}

export const PATCH_STATUS_LABELS: Record<PatchStatus, string> = {
  pending: 'Pending',
  accepted: 'Accepted',
  rejected: 'Rejected',
  validating: 'Validating',
  validated: 'Validated',
  'validation-failed': 'Validation Failed',
}

export const REVIEW_STATUS_LABELS: Record<ReviewStatus, string> = {
  queued: 'Queued',
  running: 'Running',
  completed: 'Completed',
  failed: 'Failed',
  cancelled: 'Cancelled',
}