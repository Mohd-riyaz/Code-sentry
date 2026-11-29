/**
 * Service interfaces for CodeSentry.
 * These define the contract that both the mock implementation
 * and a future FastAPI client must satisfy.
 */

import type {
  Repository,
  PullRequest,
  ReviewRun,
  Finding,
  FindingDetail,
  Patch,
  Check,
  CheckRun,
  ValidationRun,
  AuditEvent,
  GitHubWritePreview,
  UserPreferences,
  SessionState,
  Severity,
  FindingSource,
  PatchStatus,
  CheckStatus,
  ReviewStatus,
} from '@/types/domain'

export interface RepositoriesService {
  listRepositories(): Promise<Repository[]>
  getRepository(id: string): Promise<Repository | null>
}

export interface PullRequestsService {
  listPullRequests(repositoryId: string): Promise<PullRequest[]>
  getPullRequest(id: string): Promise<PullRequest | null>
}

export interface ReviewsService {
  listReviewRuns(pullRequestId: string): Promise<ReviewRun[]>
  getReviewRun(id: string): Promise<ReviewRun | null>
  startReview(pullRequestId: string, baseSha: string, headSha: string): Promise<ReviewRun>
  cancelReview(reviewRunId: string): Promise<void>
}

export interface FindingsService {
  listFindings(reviewRunId: string): Promise<Finding[]>
  getFinding(id: string): Promise<FindingDetail | null>
  getFindingById(id: string): Promise<Finding | null>
  updateFindingStatus(id: string, status: Finding['status']): Promise<void>
  filterFindings(
    reviewRunId: string,
    filters: { severity?: Severity[]; source?: FindingSource[]; status?: Finding['status'][] }
  ): Promise<Finding[]>
}

export interface PatchesService {
  listPatches(findingId: string): Promise<Patch[]>
  getPatch(id: string): Promise<Patch | null>
  requestPatch(findingId: string, instruction?: string): Promise<Patch>
  acceptPatch(patchId: string, userId: string): Promise<Patch>
  rejectPatch(patchId: string, userId: string): Promise<Patch>
}

export interface ChecksService {
  listChecks(): Promise<Check[]>
  getCheck(id: string): Promise<Check | null>
  runValidation(patchId: string): Promise<ValidationRun>
  getValidationRun(id: string): Promise<ValidationRun | null>
  getValidationRunByPatch(patchId: string): Promise<ValidationRun | null>
  listCheckRuns(validationRunId: string): Promise<CheckRun[]>
}

export interface AuditService {
  listAuditEvents(reviewRunId: string): Promise<AuditEvent[]>
}

export interface GitHubWriteService {
  previewWrite(patchId: string, action: GitHubWritePreview['action']): Promise<GitHubWritePreview>
  approveWrite(previewId: string, userId: string): Promise<GitHubWritePreview>
  executeWrite(previewId: string): Promise<GitHubWritePreview>
}

export interface UserService {
  getPreferences(): Promise<UserPreferences>
  updatePreferences(prefs: Partial<UserPreferences>): Promise<UserPreferences>
  getSessionState(): Promise<SessionState>
  updateSessionState(state: Partial<SessionState>): Promise<SessionState>
}

export interface Services {
  repositories: RepositoriesService
  pullRequests: PullRequestsService
  reviews: ReviewsService
  findings: FindingsService
  patches: PatchesService
  checks: ChecksService
  audit: AuditService
  githubWrite: GitHubWriteService
  user: UserService
}

// Service keys for dependency injection
export const SERVICE_KEYS = {
  repositories: 'repositories',
  pullRequests: 'pullRequests',
  reviews: 'reviews',
  findings: 'findings',
  patches: 'patches',
  checks: 'checks',
  audit: 'audit',
  githubWrite: 'githubWrite',
  user: 'user',
} as const