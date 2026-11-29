# CodeSentry Backend

Evidence-first, AI-assisted code review and repair backend for the CodeSentry
frontend. Modular monolith: FastAPI + Pydantic + SQLAlchemy + PostgreSQL +
Alembic + Redis/RQ + Ruff, with provider-independent GitHub, LLM, and sandbox
interfaces (mock and real implementations kept separate).

> **Status: demo-capable backend.** Demo authentication, the mock GitHub
> adapter, the deterministic mock LLM provider, and the simulated validation
> runner are fully exercised by the test suite. The real GitHub App adapter and
> the OpenAI-compatible LLM adapter are **implemented against their documented
> contracts but not verified against live services** (no credentials in this
> environment). GitHub write operations are **not implemented** and always
> refuse.

---

## 1. What works

| Area | Implemented | Verified |
|---|---|---|
| Health & dependency health | `/health`, `/health/dependencies` | ✅ tests + live |
| Demo authentication | Bearer demo token + seeded users | ✅ tests |
| GitHub auth mode (token verification) | `AUTH_MODE=github` provider | ⚠️ code only (needs real token/App) |
| Repository/PR access + per-user authorization | Mock adapter, SQL persistence, 404 isolation | ✅ tests |
| Real GitHub App read-only adapter | JWT + installation tokens, pagination, error mapping | ⚠️ code only (needs App credentials) |
| Review runs with exact base/head SHA | Queued via RQ, file snapshots, stage/progress | ✅ tests |
| Ruff static analysis | Real `ruff check` on reviewed Python files | ✅ tests (ruff in dev env) |
| Finding normalization + evidence | rule id, severity, context lines, references | ✅ tests |
| AI explanation / patch proposals | Provider interface, bounded untrusted context, Pydantic-validated output | ✅ mock; ⚠️ real adapter untested |
| Patch validation & versioning | Path/size/diff/applicability checks, accept/reject | ✅ tests |
| Validation execution | Simulated / Docker-hardened / disabled runners, 6 check states, verified-gating | ✅ simulated + disabled; ⚠️ Docker runner code, not executed here |
| Audit trail | Review, patch, validation, GitHub-write approval events | ✅ tests |
| GitHub writes | Explicit approval records only; execution returns 501 | ✅ tests (refusal) |
| Frontend HTTP service adapter | `frontend/src/api/http-services.ts` + `VITE_API_MODE` | ✅ compiled by frontend build |

## 2. Project structure

```
backend/
  app/
    api/routes/          # thin HTTP routes (health, auth, repos, reviews, findings, patches, validations, github writes)
    core/                # config, errors, security (auth), DI container
    db/                  # declarative base, engine/session
    models/              # SQLAlchemy models + string enums
    schemas/             # Pydantic schemas (camelCase JSON for the frontend)
    services/
      github/            # adapter protocol, mock adapter, GitHub App adapter
      analysis/          # analyzer protocol, Ruff runner, review pipeline
      ai/                # LLM interface, prompts, mock + OpenAI-compatible providers
      patches/           # unified-diff engine, patch lifecycle
      validation/        # validation service + sandbox runners
      audit/             # audit event service
      repositories.py reviews.py findings.py users.py seed.py
    workers/             # RQ queue, job entry points, worker CLI
    main.py
  migrations/            # Alembic env + initial migration
  tests/                 # pytest suite (SQLite, no external services)
  pyproject.toml
  requirements.lock.txt  # fully pinned dependency lockfile
  alembic.ini
  Dockerfile
  .env.example
```

## 3. Prerequisites

- Python 3.12+ (tested on 3.14.10), or Docker + Docker Compose
- PostgreSQL 16 (Docker Compose provides it)
- Redis 7 (Docker Compose provides it; not needed for tests/inline mode)
- Ruff (installed as a dependency; used for static analysis with an isolated,
  explicit rule selection: `E4,E7,E9,F,B,S`)
- Docker daemon only if you opt into `SANDBOX_MODE=docker`

## 4. Environment variables

Copy the placeholders and edit locally:

```bash
cp backend/.env.example backend/.env
```

Never commit `backend/.env` or real credentials. Key variables:

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy URL (`postgresql+psycopg://…`) | local Postgres |
| `REDIS_URL` | Redis URL for RQ | `redis://localhost:6379/0` |
| `QUEUE_BACKEND` | `rq` (Redis) or `inline` (tests/Redis-free) | `rq` |
| `AUTH_MODE` | `demo` or `github` | `demo` |
| `DEMO_AUTH_TOKEN` | Bearer token for demo auth | change me |
| `GITHUB_ADAPTER` | `mock` or `github-app` | `mock` |
| `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY_PATH` | GitHub App credentials | empty |
| `AI_PROVIDER` | `mock`, `openai-compatible`, `disabled` | `mock` |
| `AI_BASE_URL`, `AI_API_KEY`, `AI_MODEL` | Real LLM config (server-side only) | empty |
| `SANDBOX_MODE` | `simulated`, `docker`, `disabled` | `simulated` |
| `SANDBOX_*` | Docker limits (memory, CPUs, pids, timeout, network) | conservative |
| `CORS_ORIGINS` | Allowed frontend origins (comma-separated) | `http://localhost:5173` |

## 5. Local startup

### Option A — Docker Compose (Postgres + Redis + migrations + API + worker)

```bash
cp backend/.env.example backend/.env      # once
docker compose up --build                 # starts db, redis, migrate, api, worker
```

- API: http://localhost:8000
- OpenAPI docs: http://localhost:8000/docs (also `/redoc`, `/openapi.json`)
- Migrations run automatically in the `migrate` service.
- The API and worker share the same image; RQ jobs run in the `worker` service.

### Option B — host run without Redis (inline queue)

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt

# Postgres must be reachable; for a SQLite scratch run use:
export DATABASE_URL="sqlite:///./codesentry.db"
export AUTO_CREATE_SCHEMA=1        # convenience only; Alembic is canonical
export QUEUE_BACKEND=inline
.venv/bin/uvicorn app.main:app --reload --port 8000
```

> `QUEUE_BACKEND=inline` executes review/validation jobs synchronously in the
> API process. It exists for tests and Redis-free demos; production uses RQ.

### Migrations (canonical)

```bash
cd backend
export DATABASE_URL="postgresql+psycopg://codesentry:codesentry@localhost:5432/codesentry"
.venv/bin/alembic upgrade head      # apply
.venv/bin/alembic downgrade base    # roll back (verified)
.venv/bin/alembic revision --autogenerate -m "change"
```

## 6. Running tests and linting

```bash
cd backend
.venv/bin/python -m pytest tests -q
.venv/bin/python -m pytest tests -q --cov=app --cov-report=term-missing
.venv/bin/ruff check app tests migrations
.venv/bin/ruff format --check app tests migrations
```

Tests use an isolated SQLite database per test and the inline queue — no
Postgres, Redis, GitHub, or LLM credentials required.

## 7. Demo mode and its limitations

Demo mode is **on by default** (`AUTH_MODE=demo`, `GITHUB_ADAPTER=mock`,
`AI_PROVIDER=mock`, `SANDBOX_MODE=simulated`) and is clearly labeled:

- `/health` and `/api/auth/config` expose a `capabilities` block plus notices.
- `/api/repositories` returns synthetic records flagged `isMock: true`.
- Validation runs are flagged `isSimulated: true` and **never** set `verified`.
- Review/finding evidence is real for the analyzed mock files (Ruff actually
  runs); the *repositories* and *patch/validation execution environments* are
  synthetic.

Limitations to state plainly:

- Demo auth authenticates every caller as a seeded demo user. It is **not**
  production authentication. `ENVIRONMENT=production` with `AUTH_MODE=demo`
  refuses to boot.
- The mock GitHub adapter never contacts GitHub and produces no real diffs.
- The simulated sandbox executes **no repository code**; results are
  deterministic fakes. `verified` is always false under the simulated runner.
- GitHub write operations (commit/branch/push/comment/merge) are **disabled**.
  The approval endpoints record intent only and execution returns HTTP 501.

## 8. Real integrations

### GitHub App (read-only)

1. Create a GitHub App with **least privilege**:
   - Repository permissions: **Contents: Read-only**, **Pull requests: Read-only**,
     **Metadata: Read-only**.
   - No write permissions, no webhook secret required for this stage.
2. Install it on the chosen organization/repositories.
3. Set `GITHUB_ADAPTER=github-app`, `GITHUB_APP_ID`, and
   `GITHUB_APP_PRIVATE_KEY_PATH` (PEM file outside the repo, never committed).
4. Provision local users (`users.github_login`) and repository access grants
   (`repository_access`) — see `app/services/seed.py` for the model.

The adapter (`app/services/github/github_app.py`) mints app JWTs, exchanges them
for installation tokens (cached until expiry), paginates repositories/PRs/files,
reads file contents at a ref, and maps 401/403/404/429/timeouts to explicit API
errors. It exposes **no write methods**. It has not been exercised against live
GitHub here.

### AI provider

- `AI_PROVIDER=mock` (default): deterministic, offline; supports injected
  failure modes for tests (`AI_MOCK_FAILURE_MODE=malformed|timeout|error|oversized`).
- `AI_PROVIDER=openai-compatible`: server-side `AI_API_KEY`, `AI_BASE_URL`,
  `AI_MODEL`. Uses `POST {base_url}/chat/completions`. Output is validated
  (must be a unified diff for patches), sized, and treated as untrusted.
- `AI_PROVIDER=disabled`: explanation/patch endpoints return HTTP 503 with
  `service_unavailable`.

Only bounded context is sent: the finding fields plus the flagged file content,
truncated to `AI_MAX_CONTEXT_CHARS`, fenced inside
`<untrusted_repository_content>` with a system prompt that forbids following
instructions found in repository data.

### Sandbox / validation

- `SANDBOX_MODE=simulated` (default): deterministic fake results, labeled.
- `SANDBOX_MODE=disabled`: every check reports `unavailable` with an actionable
  message.
- `SANDBOX_MODE=docker` (opt-in): runs each configured check in a disposable
  container with `--network none`, non-root UID, read-only rootfs, tmpfs `/tmp`,
  memory/CPU/PID limits, `no-new-privileges`, empty environment, and a
  read-only workspace mount.
  **Security caveat:** an ordinary Docker container is *not* a sufficient
  boundary for hostile code. Use a dedicated sandbox host (gVisor/Firecracker
  or equivalent) and treat repository-controlled scripts/dependency installs as
  untrusted before enabling real execution.

Validation semantics: only accepted (or previously validated) patches may run;
the patch is re-applied to the recorded revision in a temp workspace; a run is
`verified` **only if every required check actually passed** (`isSimulated`
runs are never verified); `overallStatus` is `failed` if any check failed,
`timed-out` if any timed out, `unavailable` when nothing could run.

## 9. API contract & frontend connection

- OpenAPI/Swagger: `http://localhost:8000/docs`, schema at `/openapi.json`.
- Full frontend mapping: [`docs/frontend-api-contract.md`](../docs/frontend-api-contract.md).
- The frontend keeps mock mode by default. To use the backend:

```bash
# frontend/.env.local
VITE_API_MODE=api
VITE_API_BASE_URL=http://localhost:8000
VITE_API_TOKEN=demo-token-change-me     # demo auth only
```

`frontend/src/api/http-services.ts` implements the existing `Services`
interfaces against this API, so no UI components change. Errors are surfaced as
`ApiError` with the backend's `error.code`/`error.message`. The demo banner
changes wording in API mode to describe the actual mock adapters instead of
claiming everything is local mock data.

## 10. Known limitations / next steps

1. **Production authentication is not done.** The `github` auth mode verifies a
   user token and maps it to a provisioned user, but GitHub App user OAuth
   (installation selection, refresh, revocation callbacks) needs external setup.
2. **GitHub App and real LLM adapters are unverified against live services.**
   They are implemented behind interfaces and covered by error-path tests only.
3. **GitHub writes are intentionally absent.** A future stage needs per-operation
   approval, revision re-checks, and a hardened write path (and should never
   auto-merge or deploy).
4. **No token-level cost accounting / rate limiting per user** for real LLM
   providers.
5. **Sandbox hardening is opt-in and host-dependent**; real untrusted execution
   should move to a dedicated sandbox service.
6. Recommended next step: wire GitHub App credentials into a staging
   installation and run the review → patch → validation flow against a real
   read-only repository, then add user OAuth for production auth.
