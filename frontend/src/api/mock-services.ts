/**
 * Mock implementation of CodeSentry services.
 * Simulates network latency and maintains session-local state.
 * All data is synthetic — clearly labeled as demo mode.
 */

import {
  RepositoriesService,
  PullRequestsService,
  ReviewsService,
  FindingsService,
  PatchesService,
  ChecksService,
  AuditService,
  GitHubWriteService,
  UserService,
  Services,
} from './services'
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
import {
  MOCK_REPOSITORIES,
  MOCK_PULL_REQUESTS,
  MOCK_REVIEW_RUNS,
  MOCK_FINDINGS,
  MOCK_FINDING_DETAILS,
  MOCK_PATCHES,
  MOCK_CHECKS,
  MOCK_CHECK_RUNS,
  MOCK_VALIDATION_RUNS,
  MOCK_AUDIT_EVENTS,
  MOCK_GITHUB_WRITE_PREVIEW,
  MOCK_USER_PREFERENCES,
  MOCK_SESSION_STATE,
  getFindingsByReviewRun,
  getFindingDetail,
  getPatchesByFinding,
  getPatch,
  getValidationRun,
  getValidationRunByPatch,
  getReviewRun,
  getReviewRunsByPR,
  getPRsByRepo,
  getRepository,
  getPullRequest,
  getCheckRunsByValidation,
} from './mock-data'

// Simulated network delay (ms)
const DELAY_MS = 300
const DELAY_JITTER = 150

function delay(ms: number = DELAY_MS): Promise<void> {
  const jitter = Math.random() * DELAY_JITTER
  return new Promise((resolve) => setTimeout(resolve, ms + jitter))
}

function clone<T>(obj: T): T {
  return JSON.parse(JSON.stringify(obj))
}

// Mutable session state
let sessionState = clone(MOCK_SESSION_STATE)
let userPreferences = clone(MOCK_USER_PREFERENCES)
let patches = clone(MOCK_PATCHES)
let validationRuns = clone(MOCK_VALIDATION_RUNS)
let auditEvents = clone(MOCK_AUDIT_EVENTS)
let reviewRuns = clone(MOCK_REVIEW_RUNS)

function generateId(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`
}

function nowISO(): string {
  return new Date().toISOString()
}

function addAuditEvent(
  reviewRunId: string,
  actor: string,
  action: AuditEvent['action'],
  details: Record<string, unknown>
): void {
  auditEvents.push({
    id: generateId('audit'),
    reviewRunId,
    actor,
    action,
    details,
    timestamp: nowISO(),
  })
}

export const mockRepositoriesService: RepositoriesService = {
  async listRepositories(): Promise<Repository[]> {
    await delay()
    return clone(MOCK_REPOSITORIES)
  },
  async getRepository(id: string): Promise<Repository | null> {
    await delay()
    const repo = MOCK_REPOSITORIES.find((r) => r.id === id)
    return repo ? clone(repo) : null
  },
}

export const mockPullRequestsService: PullRequestsService = {
  async listPullRequests(repositoryId: string): Promise<PullRequest[]> {
    await delay()
    return clone(getPRsByRepo(repositoryId))
  },
  async getPullRequest(id: string): Promise<PullRequest | null> {
    await delay()
    const pr = getPullRequest(id)
    return pr ? clone(pr) : null
  },
}

export const mockReviewsService: ReviewsService = {
  async listReviewRuns(pullRequestId: string): Promise<ReviewRun[]> {
    await delay()
    return clone(getReviewRunsByPR(pullRequestId))
  },
  async getReviewRun(id: string): Promise<ReviewRun | null> {
    await delay()
    const run = reviewRuns.find((r) => r.id === id) ?? getReviewRun(id)
    return run ? clone(run) : null
  },
  async startReview(pullRequestId: string, baseSha: string, headSha: string): Promise<ReviewRun> {
    await delay(1000) // Longer delay for review start
    const pr = getPullRequest(pullRequestId)
    if (!pr) throw new Error('Pull request not found')

    const newRun: ReviewRun = {
      id: generateId('review'),
      pullRequestId,
      status: 'running',
      baseSha,
      headSha,
      triggeredBy: 'demo-user',
      startedAt: nowISO(),
      completedAt: null,
      findingsCount: 0,
      patchesAccepted: 0,
      patchesRejected: 0,
    }

    reviewRuns = [newRun, ...reviewRuns]

    // Simulate review completion after a delay
    setTimeout(() => {
      const findings = getFindingsByReviewRun(newRun.id)
      const runIndex = reviewRuns.findIndex((r) => r.id === newRun.id)
      if (runIndex >= 0) {
        reviewRuns[runIndex] = {
          ...reviewRuns[runIndex],
          status: 'completed',
          completedAt: nowISO(),
          findingsCount: findings.length,
        }
        addAuditEvent(newRun.id, 'system', 'review_started', { triggeredBy: 'manual' })
      }
    }, 3000)

    addAuditEvent(newRun.id, 'demo-user', 'review_started', { triggeredBy: 'manual' })
    return clone(newRun)
  },
  async cancelReview(reviewRunId: string): Promise<void> {
    await delay()
    const runIndex = reviewRuns.findIndex((r) => r.id === reviewRunId)
    if (runIndex >= 0) {
      reviewRuns[runIndex] = { ...reviewRuns[runIndex], status: 'cancelled' }
    }
  },
}

export const mockFindingsService: FindingsService = {
  async listFindings(reviewRunId: string): Promise<Finding[]> {
    await delay()
    return clone(getFindingsByReviewRun(reviewRunId))
  },
  async getFinding(id: string): Promise<FindingDetail | null> {
    await delay()
    const detail = MOCK_FINDING_DETAILS.get(id)
    if (detail) return clone(detail)

    const finding = MOCK_FINDINGS.find((f) => f.id === id)
    if (!finding) return null

    return clone({
      ...finding,
      context: {
        beforeLines: [],
        highlightedLine: finding.codeSnippet ?? '',
        afterLines: [],
      },
      evidence: {
        ruleId: null,
        ruleDescription: null,
        references: [],
      },
      aiExplanation: null,
    })
  },
  async getFindingById(id: string): Promise<Finding | null> {
    await delay()
    const finding = MOCK_FINDINGS.find((f) => f.id === id)
    return finding ? clone(finding) : null
  },
  async updateFindingStatus(id: string, status: Finding['status']): Promise<void> {
    await delay()
    const findingIndex = MOCK_FINDINGS.findIndex((f) => f.id === id)
    if (findingIndex >= 0) {
      MOCK_FINDINGS[findingIndex] = { ...MOCK_FINDINGS[findingIndex], status, updatedAt: nowISO() }
    }
    if (status === 'dismissed') {
      sessionState = { ...sessionState, dismissedFindingIds: [...sessionState.dismissedFindingIds, id] }
    }
  },
  async filterFindings(
    reviewRunId: string,
    filters: { severity?: Severity[]; source?: FindingSource[]; status?: Finding['status'][] }
  ): Promise<Finding[]> {
    await delay()
    let findings = getFindingsByReviewRun(reviewRunId)

    if (filters.severity?.length) {
      findings = findings.filter((f) => filters.severity!.includes(f.severity))
    }
    if (filters.source?.length) {
      findings = findings.filter((f) => filters.source!.includes(f.source))
    }
    if (filters.status?.length) {
      findings = findings.filter((f) => filters.status!.includes(f.status))
    }

    return clone(findings)
  },
}

export const mockPatchesService: PatchesService = {
  async listPatches(findingId: string): Promise<Patch[]> {
    await delay()
    return clone(getPatchesByFinding(findingId))
  },
  async getPatch(id: string): Promise<Patch | null> {
    await delay()
    const patch = patches.find((p) => p.id === id) ?? getPatch(id)
    return patch ? clone(patch) : null
  },
  async requestPatch(findingId: string, instruction?: string): Promise<Patch> {
    await delay(1500) // Simulate AI generation time
    const finding = MOCK_FINDINGS.find((f) => f.id === findingId)
    if (!finding) throw new Error('Finding not found')

    const existingPatches = getPatchesByFinding(findingId)
    const newPatch: Patch = {
      id: generateId('patch'),
      findingId,
      version: existingPatches.length + 1,
      revision: 1,
      unifiedDiff: generateMockDiff(finding, instruction),
      status: 'pending',
      decidedBy: null,
      decidedAt: null,
      validationRunId: null,
      createdAt: nowISO(),
      updatedAt: nowISO(),
    }

    patches = [newPatch, ...patches]
    addAuditEvent(finding.reviewRunId, 'system', 'patch_generated', {
      findingId,
      patchId: newPatch.id,
      instruction: instruction ?? null,
    })
    return clone(newPatch)
  },
  async acceptPatch(patchId: string, userId: string): Promise<Patch> {
    await delay()
    const patchIndex = patches.findIndex((p) => p.id === patchId)
    if (patchIndex < 0) throw new Error('Patch not found')

    const patch = patches[patchIndex]
    const updatedPatch: Patch = {
      ...patch,
      status: 'accepted',
      decidedBy: userId,
      decidedAt: nowISO(),
      updatedAt: nowISO(),
    }
    patches[patchIndex] = updatedPatch

    sessionState = {
      ...sessionState,
      acceptedPatchIds: [...sessionState.acceptedPatchIds, patchId],
      rejectedPatchIds: sessionState.rejectedPatchIds.filter((id) => id !== patchId),
    }

    // Update review run counts
    const finding = MOCK_FINDINGS.find((f) => f.id === patch.findingId)
    if (finding) {
      const runIndex = reviewRuns.findIndex((r) => r.id === finding.reviewRunId)
      if (runIndex >= 0) {
        reviewRuns[runIndex] = {
          ...reviewRuns[runIndex],
          patchesAccepted: reviewRuns[runIndex].patchesAccepted + 1,
        }
      }
    }

    addAuditEvent(patch.findingId, userId, 'patch_accepted', { patchId })
    return clone(updatedPatch)
  },
  async rejectPatch(patchId: string, userId: string): Promise<Patch> {
    await delay()
    const patchIndex = patches.findIndex((p) => p.id === patchId)
    if (patchIndex < 0) throw new Error('Patch not found')

    const patch = patches[patchIndex]
    const updatedPatch: Patch = {
      ...patch,
      status: 'rejected',
      decidedBy: userId,
      decidedAt: nowISO(),
      updatedAt: nowISO(),
    }
    patches[patchIndex] = updatedPatch

    sessionState = {
      ...sessionState,
      rejectedPatchIds: [...sessionState.rejectedPatchIds, patchId],
      acceptedPatchIds: sessionState.acceptedPatchIds.filter((id) => id !== patchId),
    }

    const finding = MOCK_FINDINGS.find((f) => f.id === patch.findingId)
    if (finding) {
      const runIndex = reviewRuns.findIndex((r) => r.id === finding.reviewRunId)
      if (runIndex >= 0) {
        reviewRuns[runIndex] = {
          ...reviewRuns[runIndex],
          patchesRejected: reviewRuns[runIndex].patchesRejected + 1,
        }
      }
    }

    addAuditEvent(patch.findingId, userId, 'patch_rejected', { patchId })
    return clone(updatedPatch)
  },
}

function generateMockDiff(finding: Finding, instruction?: string): string {
  const filePath = finding.filePath
  const line = finding.lineNumber ?? 1

  if (finding.source === 'ai-suggestion') {
    return `--- a/${filePath}
+++ b/${filePath}
@@ -${Math.max(1, line - 3)},${7} +${Math.max(1, line - 3)},${7} @@
 ${instruction ? `// AI Suggestion: ${instruction}` : '// AI Suggested Fix'}
-context: original implementation
+context: improved implementation based on AI analysis
-function handleData(input) {
-  return process(input)
+async function handleData(input) {
+  const validated = validateInput(input)
+  return await process(validated)
 }
-// end of function
`
  }

  // Static analysis fix
  return `--- a/${filePath}
+++ b/${filePath}
@@ -${Math.max(1, line - 2)},${5} +${Math.max(1, line - 2)},${5} @@
 ${finding.codeSnippet ? `-${finding.codeSnippet.trim()}` : '-// problematic code'}
+${finding.suggestion ? `+// Fixed: ${finding.suggestion}` : '+// Fixed per linting rule'}
`
}

export const mockChecksService: ChecksService = {
  async listChecks(): Promise<Check[]> {
    await delay()
    return clone(MOCK_CHECKS)
  },
  async getCheck(id: string): Promise<Check | null> {
    await delay()
    const check = MOCK_CHECKS.find((c) => c.id === id)
    return check ? clone(check) : null
  },
  async runValidation(patchId: string): Promise<ValidationRun> {
    await delay(500)
    const patch = patches.find((p) => p.id === patchId) ?? getPatch(patchId)
    if (!patch) throw new Error('Patch not found')

    const existingValidation = validationRuns.find((v) => v.patchId === patchId)
    if (existingValidation && existingValidation.status === 'running') {
      return clone(existingValidation)
    }

    const validationRun: ValidationRun = {
      id: generateId('validation'),
      patchId,
      status: 'running',
      overallStatus: 'passed',
      checkRuns: [],
      startedAt: nowISO(),
      completedAt: null,
    }

    validationRuns = [validationRun, ...validationRuns]
    patches = patches.map((p) => (p.id === patchId ? { ...p, status: 'validating', validationRunId: validationRun.id } : p))

    // Simulate validation checks running
    setTimeout(async () => {
      const checkRuns = await simulateCheckRuns(patchId, validationRun.id)
      const overallStatus = computeOverallStatus(checkRuns)

      const completedRun: ValidationRun = {
        ...validationRun,
        status: 'completed',
        overallStatus,
        checkRuns,
        completedAt: nowISO(),
      }

      const valIndex = validationRuns.findIndex((v) => v.id === validationRun.id)
      if (valIndex >= 0) validationRuns[valIndex] = completedRun

      patches = patches.map((p) =>
        p.id === patchId
          ? { ...p, status: overallStatus === 'passed' ? 'validated' : 'validation-failed' }
          : p
      )

      addAuditEvent(patch.findingId!, 'system', 'validation_started', {
        patchId,
        validationRunId: validationRun.id,
      })
      addAuditEvent(patch.findingId!, 'system', 'validation_completed', {
        validationRunId: validationRun.id,
        overallStatus,
      })
    }, 2000)

    addAuditEvent(patch.findingId!, 'system', 'validation_started', {
      patchId,
      validationRunId: validationRun.id,
    })
    return clone(validationRun)
  },
  async getValidationRun(id: string): Promise<ValidationRun | null> {
    await delay()
    const run = validationRuns.find((v) => v.id === id) ?? getValidationRun(id)
    return run ? clone(run) : null
  },
  async getValidationRunByPatch(patchId: string): Promise<ValidationRun | null> {
    await delay()
    const run = validationRuns.find((v) => v.patchId === patchId) ?? getValidationRunByPatch(patchId)
    return run ? clone(run) : null
  },
  async listCheckRuns(validationRunId: string): Promise<CheckRun[]> {
    await delay()
    return clone(getCheckRunsByValidation(validationRunId))
  },
}

async function simulateCheckRuns(patchId: string, validationRunId: string): Promise<CheckRun[]> {
  const checks = MOCK_CHECKS.filter((c) => c.enabled)
  const runs: CheckRun[] = []

  for (const check of checks) {
    const startTime = Date.now()
    await delay(100 + Math.random() * 500)
    const durationMs = Date.now() - startTime

    let status: CheckStatus = 'passed'
    let output = ''

    // Deterministic but varied results based on patch
    const hash = patchId.split('-').reduce((a, b) => a + b.charCodeAt(0), 0)
    const checkHash = hash + check.id.charCodeAt(0)

    if (check.id === 'check-2' && patchId === 'patch-2') {
      status = 'failed'
      output = 'ESLint error: src/api/client.ts:128:14 - Unexpected any. Specify a type instead.'
    } else if (check.id === 'check-3' && patchId === 'patch-7') {
      status = 'failed'
      output = 'Tests: 44 passed, 2 failed. Failures in useWebSocket.test.ts: reconnection logic.'
    } else if (check.id === 'check-7') {
      status = 'not-configured'
      output = 'Bundle size check not configured for this repository.'
    } else if (check.id === 'check-5' && patchId === 'patch-5') {
      status = 'unavailable'
      output = 'Security scanner service temporarily unavailable.'
    } else {
      const categoryOutputs: Record<string, string> = {
        lint: 'ESLint passed. 0 errors, 0 warnings.',
        test: 'Tests passed. Coverage within threshold.',
        build: 'Build successful.',
        security: 'Security scan passed. No vulnerabilities found.',
        custom: 'Custom check passed.',
      }
      output = categoryOutputs[check.category] || 'Check passed.'
    }

    runs.push({
      id: generateId('cr'),
      patchId,
      checkId: check.id,
      status,
      durationMs,
      output,
      startedAt: new Date(startTime).toISOString(),
      completedAt: new Date().toISOString(),
    })
  }

  return runs
}

function computeOverallStatus(runs: CheckRun[]): CheckStatus {
  const statuses = runs.map((r) => r.status)
  if (statuses.includes('failed')) return 'failed'
  if (statuses.includes('timed-out')) return 'timed-out'
  if (statuses.every((s) => s === 'passed')) return 'passed'
  if (statuses.every((s) => s === 'passed' || s === 'skipped' || s === 'not-configured' || s === 'unavailable')) {
    return 'passed'
  }
  return 'passed'
}

export const mockAuditService: AuditService = {
  async listAuditEvents(reviewRunId: string): Promise<AuditEvent[]> {
    await delay()
    return clone(auditEvents.filter((e) => e.reviewRunId === reviewRunId).sort((a, b) => a.timestamp.localeCompare(b.timestamp)))
  },
}

export const mockGitHubWriteService: GitHubWriteService = {
  async previewWrite(patchId: string, action: GitHubWritePreview['action']): Promise<GitHubWritePreview> {
    await delay()
    const patch = patches.find((p) => p.id === patchId) ?? getPatch(patchId)
    if (!patch) throw new Error('Patch not found')

    const preview: GitHubWritePreview = {
      ...clone(MOCK_GITHUB_WRITE_PREVIEW),
      id: generateId('github-write'),
      patchId,
      action,
      status: 'pending_approval',
      requestedBy: 'demo-user',
      requestedAt: nowISO(),
      approvedBy: null,
      approvedAt: null,
    }

    addAuditEvent(patch.findingId!, 'demo-user', 'github_write_requested', {
      patchId,
      previewId: preview.id,
      action,
    })
    return preview
  },
  async approveWrite(previewId: string, userId: string): Promise<GitHubWritePreview> {
    await delay()
    const preview = { ...MOCK_GITHUB_WRITE_PREVIEW, id: previewId }
    const approved: GitHubWritePreview = {
      ...preview,
      status: 'approved',
      approvedBy: userId,
      approvedAt: nowISO(),
    }
    addAuditEvent(preview.patchId, userId, 'github_write_approved', { previewId })
    return approved
  },
  async executeWrite(previewId: string): Promise<GitHubWritePreview> {
    await delay(1000)
    const preview = { ...MOCK_GITHUB_WRITE_PREVIEW, id: previewId }
    const executed: GitHubWritePreview = {
      ...preview,
      status: 'executed',
    }
    addAuditEvent(preview.patchId, 'system', 'github_write_executed', { previewId })
    return executed
  },
}

export const mockUserService: UserService = {
  async getPreferences(): Promise<UserPreferences> {
    await delay()
    return clone(userPreferences)
  },
  async updatePreferences(prefs: Partial<UserPreferences>): Promise<UserPreferences> {
    await delay()
    userPreferences = { ...userPreferences, ...prefs }
    return clone(userPreferences)
  },
  async getSessionState(): Promise<SessionState> {
    await delay()
    return clone(sessionState)
  },
  async updateSessionState(state: Partial<SessionState>): Promise<SessionState> {
    await delay()
    sessionState = { ...sessionState, ...state }
    return clone(sessionState)
  },
}

export const mockServices: Services = {
  repositories: mockRepositoriesService,
  pullRequests: mockPullRequestsService,
  reviews: mockReviewsService,
  findings: mockFindingsService,
  patches: mockPatchesService,
  checks: mockChecksService,
  audit: mockAuditService,
  githubWrite: mockGitHubWriteService,
  user: mockUserService,
}

// Reset function for testing
export function resetMockServices(): void {
  sessionState = clone(MOCK_SESSION_STATE)
  userPreferences = clone(MOCK_USER_PREFERENCES)
  patches = clone(MOCK_PATCHES)
  validationRuns = clone(MOCK_VALIDATION_RUNS)
  auditEvents = clone(MOCK_AUDIT_EVENTS)
  reviewRuns = clone(MOCK_REVIEW_RUNS)
}