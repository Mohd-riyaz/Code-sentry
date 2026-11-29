/**
 * API client for CodeSentry.
 * Provides a unified interface to access all services.
 * Can be swapped between mock and real implementations.
 */

import { Services, SERVICE_KEYS, type Services as ServicesType } from './services'
import { mockServices, resetMockServices } from './mock-services'
import { apiConfigFromEnv, createHttpServices } from './http-services'

/**
 * Data source selection:
 * - default: mock services (demo mode, no backend required)
 * - VITE_API_MODE=api: the FastAPI backend via ./http-services
 * Tests and local demos keep using mock mode.
 */
export const isApiMode = import.meta.env.VITE_API_MODE === 'api'

let currentServices: ServicesType = isApiMode ? createHttpServices(apiConfigFromEnv()) : mockServices

export function getServices(): ServicesType {
  return currentServices
}

export function setServices(services: ServicesType): void {
  currentServices = services
}

export function useMockServices(): void {
  resetMockServices()
  currentServices = mockServices
}

// React Query keys
export const queryKeys = {
  repositories: {
    all: ['repositories'] as const,
    detail: (id: string) => ['repositories', id] as const,
  },
  pullRequests: {
    all: (repoId: string) => ['pullRequests', repoId] as const,
    detail: (id: string) => ['pullRequests', id] as const,
  },
  reviews: {
    all: (prId: string) => ['reviews', prId] as const,
    detail: (id: string) => ['reviews', id] as const,
  },
  findings: {
    all: (reviewRunId: string) => ['findings', reviewRunId] as const,
    detail: (id: string) => ['findings', id] as const,
    filtered: (reviewRunId: string, filters: Record<string, unknown>) =>
      ['findings', reviewRunId, 'filtered', filters] as const,
  },
  patches: {
    all: (findingId: string) => ['patches', findingId] as const,
    detail: (id: string) => ['patches', id] as const,
  },
  checks: {
    all: ['checks'] as const,
    validation: (id: string) => ['checks', 'validation', id] as const,
    validationByPatch: (patchId: string) => ['checks', 'validation', 'patch', patchId] as const,
    runs: (validationId: string) => ['checks', 'runs', validationId] as const,
  },
  audit: {
    all: (reviewRunId: string) => ['audit', reviewRunId] as const,
  },
  githubWrite: {
    preview: (patchId: string) => ['githubWrite', 'preview', patchId] as const,
  },
  user: {
    preferences: ['user', 'preferences'] as const,
    session: ['user', 'session'] as const,
  },
} as const