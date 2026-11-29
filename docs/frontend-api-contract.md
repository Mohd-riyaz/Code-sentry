# Frontend ↔ Backend API Contract

This document maps the **existing** CodeSentry frontend service interfaces
(`frontend/src/api/services.ts`) and domain types (`frontend/src/types/domain.ts`)
onto the FastAPI backend. No page or component was redesigned.

- Frontend adapter: `frontend/src/api/http-services.ts`
- Switch: `VITE_API_MODE=api` (default remains `mock`, unchanged)
- Backend OpenAPI: `/docs`, `/redoc`, `/openapi.json`

All responses use **camelCase** keys. Datetimes are ISO-8601 with a UTC offset.
List endpoints accept `limit` (1–200) and `offset` and return `X-Total-Count`.

## 1. Method mapping

### RepositoriesService

| Frontend method | Backend endpoint |
|---|---|
| `listRepositories()` | `GET /api/repositories` (also `POST /api/repositories/sync`) |
| `getRepository(id)` | `GET /api/repositories/{id}` |

### PullRequestsService

| Frontend method | Backend endpoint |
|---|---|
| `listPullRequests(repositoryId)` | `GET /api/repositories/{repository_id}/pull-requests` |
| `getPullRequest(id)` | `GET /api/pull-requests/{id}` |
| — (extra) | `GET /api/repositories/{repository_id}/pull-requests/{pr_number}` → metadata + changed files |

### ReviewsService

| Frontend method | Backend endpoint |
|---|---|
| `listReviewRuns(pullRequestId)` | `GET /api/reviews?pullRequestId=…` |
| `getReviewRun(id)` | `GET /api/reviews/{id}` |
| `startReview(pullRequestId, baseSha, headSha)` | `POST /api/reviews` `{pullRequestId, baseSha?, headSha?}` → 201 |
| `cancelReview(id)` | `POST /api/reviews/{id}/cancel` |

`startReview` records the exact base/head SHA (defaults to the PR's current
SHA). Reviews run asynchronously via Redis/RQ; poll `getReviewRun` for
`status`/`progress`/`analysisStatus`.

### FindingsService

| Frontend method | Backend endpoint |
|---|---|
| `listFindings(reviewRunId)` | `GET /api/reviews/{review_id}/findings` |
| `filterFindings(reviewRunId, filters)` | `GET /api/reviews/{review_id}/findings?severity=…&source=…&status=…` |
| `getFinding(id)` → `FindingDetail` | `GET /api/findings/{id}` |
| `getFindingById(id)` | `GET /api/findings/{id}` (same detail shape, superset of `Finding`) |
| `updateFindingStatus(id, status)` | `PATCH /api/findings/{id}` `{status}` |
| — (extra) | `POST /api/findings/{id}/explanation` → `{explanation, provider, model, isAiGenerated, disclaimer}` |

### PatchesService

| Frontend method | Backend endpoint |
|---|---|
| `listPatches(findingId)` | `GET /api/findings/{finding_id}/patches` |
| `getPatch(id)` | `GET /api/patches/{id}` |
| `requestPatch(findingId, instruction?)` | `POST /api/findings/{finding_id}/patches` `{instruction?}` |
| — (required by spec) | `POST /api/reviews/{review_id}/patches` `{findingId, instruction?}` |
| `acceptPatch(patchId, userId)` | `POST /api/patches/{id}/decision` `{decision:"accept"}` |
| `rejectPatch(patchId, userId)` | `POST /api/patches/{id}/decision` `{decision:"reject", reason?}` |

The authenticated user is the decision actor; the frontend's `userId` argument
is not trusted or required.

### ChecksService

| Frontend method | Backend endpoint |
|---|---|
| `listChecks()` | `GET /api/checks` |
| `getCheck(id)` | `GET /api/checks/{id}` |
| `runValidation(patchId)` | `POST /api/patches/{id}/validation` → 202 (async) |
| `getValidationRun(id)` | `GET /api/validations/{id}` |
| `getValidationRunByPatch(patchId)` | `GET /api/patches/{id}/validation` (null when never run) |
| `listCheckRuns(validationRunId)` | `GET /api/validations/{id}/check-runs` |
| — (required by spec) | `GET /api/patches/{id}/checks` |

### AuditService

| Frontend method | Backend endpoint |
|---|---|
| `listAuditEvents(reviewRunId)` | `GET /api/reviews/{id}/audit-events` |

### GitHubWriteService

| Frontend method | Backend endpoint | Behaviour |
|---|---|---|
| `previewWrite(patchId, action)` | `POST /api/patches/{id}/github-writes` | Records an approval request; `writeDisabled: true` |
| `approveWrite(previewId, userId)` | `POST /api/github-writes/{id}/approve` | Records approval (self-approval refused) |
| `executeWrite(previewId)` | `POST /api/github-writes/{id}/execute` | **Always 501** `github_write_disabled` — no write is performed |

### UserService

| Frontend method | Backend endpoint |
|---|---|
| `getPreferences()` | `GET /api/me/preferences` |
| `updatePreferences(prefs)` | `PATCH /api/me/preferences` |
| `getSessionState()` | `GET /api/me/session` |
| `updateSessionState(state)` | `PATCH /api/me/session` |

Extras: `GET /api/me`, `GET /api/auth/config`, `GET /health`,
`GET /health/dependencies`.

## 2. Type mapping

The backend response models are named after the frontend types and serialize
with identical field names.

| Frontend type | Backend schema |
|---|---|
| `Repository` | `RepositoryOut` (adds `isMock`, `installationId`) |
| `PullRequest` | `PullRequestOut` (adds `isMock`); detail adds `changedFiles` |
| `ReviewRun` | `ReviewRunOut` (adds `repositoryId`, `prNumber`, `analysisStatus`, `analysisMessage`, `progress`, `stage`, `error`) |
| `Finding` | `FindingOut` (adds `isAiGenerated`) |
| `FindingDetail` | `FindingDetailOut` (`context`, `evidence`, `aiExplanation`) |
| `Patch` | `PatchOut` (adds `reviewRunId`, `baseSha`, `headSha`, `files`, `additions`, `deletions`, `applicable`, `applicabilityError`, `generator`, `instruction`, `decisionReason`) |
| `Check` | `CheckOut` (adds `required`) |
| `CheckRun` | `CheckRunOut` (adds `exitCode`, `required`, `isSimulated`, `failureReason`) |
| `ValidationRun` | `ValidationRunOut` (adds `runner`, `isSimulated`, `verified`, `requiredChecksTotal/Passed`, `message`) |
| `AuditEvent` | `AuditEventOut` (`createdAt` exposed as `timestamp`) |
| `UserPreferences` / `SessionState` | `UserPreferencesOut` / `SessionStateOut` |

Enum values are identical to the frontend unions (e.g. `timed-out`,
`not-configured`, `validation-failed`).

## 3. Demo data fidelity

Seeded demo IDs match the frontend mock dataset so URLs/screens look the same:
`repo-1…repo-4`, `pr-1…pr-5` (PR numbers 247, 89, 156, 312, 245). Review,
finding, patch, and validation IDs are server-generated. Mock repositories are
flagged `isMock: true`.

## 4. Error format

```json
{ "error": { "code": "not_found", "message": "Review run 'x' not found.", "details": {} } }
```

Common codes: `unauthorized` (401), `forbidden` (403), `not_found` (404 — also
used instead of 403 for other users' resources), `conflict` (409),
`validation_error` (422), `payload_too_large` (413), `upstream_error` (502),
`upstream_timeout` (504), `github_rate_limited` (429), `service_unavailable`
(503), `github_write_disabled` (501).

The frontend adapter throws `ApiError` with `status`, `code`, `message`, and
`details` so existing `onError` handlers (alerts/logging) keep working.

## 5. Known behavioural differences vs mock services

1. **Async reviews/validation.** The mock resolves them on a timer. The backend
   queues them; the UI's existing React Query polling/refetch patterns apply.
   With `QUEUE_BACKEND=inline` they resolve synchronously (as in tests).
2. **`decidedBy` / `triggeredBy` / audit `actor`** are the authenticated user's
   email, not the mock's `'demo-user'`.
3. **`getFindingById`** returns the detail shape; it is a superset of `Finding`.
4. **Simulated validation never sets `verified: true`.** A patch can reach
   `status: "validated"` when all required checks pass, while `verified` stays
   false and `isSimulated` stays true — the UI already warns that this is demo
   data.
5. **`githubWrite.executeWrite` always fails** with `ApiError(code:
   "github_write_disabled")`. No GitHub write is implemented in this stage.
