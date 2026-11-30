/**
 * HTTP implementation of the CodeSentry service interfaces.
 *
 * This is the only file the backend integration adds to the frontend. It
 * implements the existing `Services` contract from `./services` against the
 * FastAPI backend, so pages and components stay unchanged.
 *
 * Enable it with VITE_API_MODE=api (mock mode remains the default).
 * The demo token is a development/demo credential only, never a real secret.
 */

import type {
  AuditEvent,
  Check,
  CheckRun,
  Finding,
  FindingDetail,
  GitHubWritePreview,
  Patch,
  PullRequest,
  Repository,
  ReviewRun,
  SessionState,
  UserPreferences,
  ValidationRun,
} from '@/types/domain'
import type {
  AuditService,
  ChecksService,
  FindingsService,
  GitHubWriteService,
  PatchesService,
  PullRequestsService,
  RepositoriesService,
  ReviewsService,
  Services,
  UserService,
} from './services'

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: Record<string, unknown>

  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export interface ApiConfig {
  baseUrl: string
  token?: string
  demoUser?: string
  fetchImpl?: typeof fetch
  useSession?: boolean
}

const JSON_HEADERS = { 'Content-Type': 'application/json' }

function createRequester(config: ApiConfig) {
  const base = config.baseUrl.replace(/\/$/, '')
  const doFetch = config.fetchImpl ?? globalThis.fetch

  return async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = { ...(init.headers as Record<string, string>) }
    if (!config.useSession && config.token) {
      headers.Authorization = `Bearer ${config.token}`
    }

    if (!config.useSession && config.demoUser) {
      headers['X-Demo-User'] = config.demoUser
    }
    let response: Response
    try {
      response = await doFetch(`${base}${path}`, {
        ...init,
        headers,
        credentials: config.useSession
          ? 'include'
          : (init.credentials ?? 'same-origin'),
      })
    } catch (cause) {
      throw new ApiError(0, 'network_error', 'Could not reach the CodeSentry API.', {
        cause: String(cause),
      })
    }
    if (response.status === 204) return undefined as T
    const text = await response.text()
    let payload: unknown = undefined
    if (text) {
      try {
        payload = JSON.parse(text)
      } catch {
        payload = undefined
      }
    }
    if (!response.ok) {
      const envelope = payload as { error?: { code?: string; message?: string; details?: Record<string, unknown> } } | undefined
      const error = envelope?.error
      throw new ApiError(
        response.status,
        error?.code ?? 'http_error',
        error?.message ?? `Request failed with HTTP ${response.status}.`,
        error?.details ?? {}
      )
    }
    return payload as T
  }
}

export function createHttpServices(config: ApiConfig): Services {
  const request = createRequester(config)

  const repositories: RepositoriesService = {
    listRepositories: () => request<Repository[]>('/api/repositories'),
    getRepository: (id) => request<Repository | null>(`/api/repositories/${encodeURIComponent(id)}`),
  }

  const pullRequests: PullRequestsService = {
    listPullRequests: (repositoryId) =>
      request<PullRequest[]>(`/api/repositories/${encodeURIComponent(repositoryId)}/pull-requests`),
    getPullRequest: (id) => request<PullRequest | null>(`/api/pull-requests/${encodeURIComponent(id)}`),
  }

  const reviews: ReviewsService = {
    listReviewRuns: (pullRequestId) =>
      request<ReviewRun[]>(`/api/reviews?pullRequestId=${encodeURIComponent(pullRequestId)}`),
    getReviewRun: (id) => request<ReviewRun | null>(`/api/reviews/${encodeURIComponent(id)}`),
    startReview: (pullRequestId, baseSha, headSha) =>
      request<ReviewRun>('/api/reviews', {
        method: 'POST',
        headers: JSON_HEADERS,
        body: JSON.stringify({ pullRequestId, baseSha, headSha }),
      }),
    cancelReview: async (reviewRunId) => {
      await request<ReviewRun>(`/api/reviews/${encodeURIComponent(reviewRunId)}/cancel`, {
        method: 'POST',
      })
    },
  }

  const findings: FindingsService = {
    listFindings: (reviewRunId) =>
      request<Finding[]>(`/api/reviews/${encodeURIComponent(reviewRunId)}/findings`),
    getFinding: (id) => request<FindingDetail | null>(`/api/findings/${encodeURIComponent(id)}`),
    getFindingById: async (id) => {
      const detail = await request<FindingDetail | null>(`/api/findings/${encodeURIComponent(id)}`)
      return detail
    },
    updateFindingStatus: async (id, status) => {
      await request<Finding>(`/api/findings/${encodeURIComponent(id)}`, {
        method: 'PATCH',
        headers: JSON_HEADERS,
        body: JSON.stringify({ status }),
      })
    },
    filterFindings: async (reviewRunId, filters) => {
      const params = new URLSearchParams()
      filters.severity?.forEach((value) => params.append('severity', value))
      filters.source?.forEach((value) => params.append('source', value))
      filters.status?.forEach((value) => params.append('status', value))
      const query = params.toString()
      const suffix = query ? `?${query}` : ''
      return request<Finding[]>(`/api/reviews/${encodeURIComponent(reviewRunId)}/findings${suffix}`)
    },
  }

  const patches: PatchesService = {
    listPatches: (findingId) =>
      request<Patch[]>(`/api/findings/${encodeURIComponent(findingId)}/patches`),
    getPatch: (id) => request<Patch | null>(`/api/patches/${encodeURIComponent(id)}`),
    requestPatch: (findingId, instruction) =>
      request<Patch>(`/api/findings/${encodeURIComponent(findingId)}/patches`, {
        method: 'POST',
        headers: JSON_HEADERS,
        body: JSON.stringify(instruction ? { instruction } : {}),
      }),
    acceptPatch: (patchId) =>
      request<Patch>(`/api/patches/${encodeURIComponent(patchId)}/decision`, {
        method: 'POST',
        headers: JSON_HEADERS,
        body: JSON.stringify({ decision: 'accept' }),
      }),
    rejectPatch: (patchId) =>
      request<Patch>(`/api/patches/${encodeURIComponent(patchId)}/decision`, {
        method: 'POST',
        headers: JSON_HEADERS,
        body: JSON.stringify({ decision: 'reject' }),
      }),
  }

  const checks: ChecksService = {
    listChecks: () => request<Check[]>('/api/checks'),
    getCheck: (id) => request<Check | null>(`/api/checks/${encodeURIComponent(id)}`),
    runValidation: (patchId) =>
      request<ValidationRun>(`/api/patches/${encodeURIComponent(patchId)}/validation`, {
        method: 'POST',
      }),
    getValidationRun: (id) => request<ValidationRun | null>(`/api/validations/${encodeURIComponent(id)}`),
    getValidationRunByPatch: (patchId) =>
      request<ValidationRun | null>(`/api/patches/${encodeURIComponent(patchId)}/validation`),
    listCheckRuns: (validationRunId) =>
      request<CheckRun[]>(`/api/validations/${encodeURIComponent(validationRunId)}/check-runs`),
  }

  const audit: AuditService = {
    listAuditEvents: (reviewRunId) =>
      request<AuditEvent[]>(`/api/reviews/${encodeURIComponent(reviewRunId)}/audit-events`),
  }

  // This backend stage records approval intent only; no GitHub write exists.
  const githubWrite: GitHubWriteService = {
    previewWrite: (patchId, action) =>
      request<GitHubWritePreview>(`/api/patches/${encodeURIComponent(patchId)}/github-writes`, {
        method: 'POST',
        headers: JSON_HEADERS,
        body: JSON.stringify({ action }),
      }),
    approveWrite: (previewId) =>
      request<GitHubWritePreview>(`/api/github-writes/${encodeURIComponent(previewId)}/approve`, {
        method: 'POST',
      }),
    executeWrite: async (previewId) => {
      // The backend refuses (501) and returns a structured error.
      return request<GitHubWritePreview>(`/api/github-writes/${encodeURIComponent(previewId)}/execute`, {
        method: 'POST',
      })
    },
  }

  const user: UserService = {
    getPreferences: () => request<UserPreferences>('/api/me/preferences'),
    updatePreferences: (prefs) =>
      request<UserPreferences>('/api/me/preferences', {
        method: 'PATCH',
        headers: JSON_HEADERS,
        body: JSON.stringify(prefs),
      }),
    getSessionState: () => request<SessionState>('/api/me/session'),
    updateSessionState: (state) =>
      request<SessionState>('/api/me/session', {
        method: 'PATCH',
        headers: JSON_HEADERS,
        body: JSON.stringify(state),
      }),
  }

  return { repositories, pullRequests, reviews, findings, patches, checks, audit, githubWrite, user }
}

export function apiConfigFromEnv(): ApiConfig {
  const env = import.meta.env
  const useSession = env.VITE_USE_SESSION === 'true'

  return {
    baseUrl: env.VITE_API_BASE_URL ?? 'http://localhost:8000',
    useSession,
    token: useSession
      ? undefined
      : (env.VITE_API_TOKEN ?? 'demo-token-change-me'),
    demoUser: useSession
      ? undefined
      : env.VITE_API_DEMO_USER,
  }
}
