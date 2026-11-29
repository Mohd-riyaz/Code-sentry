# CodeSentry

CodeSentry is an AI-assisted code review and repair application for GitHub pull requests. It analyzes Python changes, presents findings with source evidence, and can request a proposed patch from an AI provider.

The project follows an evidence-first workflow: users inspect proposed changes and check results before deciding what to do.

## Current project status

CodeSentry is under development. The following workflow has been exercised locally:

1. Connect a GitHub App with read-only repository access.
2. Select a repository and pull request.
3. Run Ruff analysis on changed Python files.
4. Inspect a finding and request an AI-generated patch.
5. Download a specific GitHub revision and prepare a temporary patched workspace.

**Real isolated test execution is not ready.** The validation sandbox should remain disabled until the execution environment and integrated workflow are completed and tested. Patches must not be presented as verified based on simulated checks.

GitHub write operations, including committing, pushing, and merging through CodeSentry, are currently disabled.

## Project structure

```text
Code-Sentry/
├── backend/                # FastAPI application, worker, services, and tests
├── frontend/               # React and TypeScript interface
├── docs/                   # Supporting documentation and API mapping
├── docker-compose.yml      # Local API, worker, database, and Redis services
└── README.md
```

The backend is organized into modules for GitHub access, analysis, AI, patches, validation, and audit history.

## Technology stack

| Area | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI, Pydantic |
| Database | PostgreSQL, SQLAlchemy, Alembic |
| Background jobs | Redis and RQ |
| Static analysis | Ruff |
| GitHub integration | GitHub App |
| AI provider | OpenAI-compatible API adapter |
| Local services | Docker Compose |
| Tests | pytest and frontend tests |

## How the review workflow works

1. A user selects an authorized repository and pull request.
2. CodeSentry records the pull request's base and head commit SHAs.
3. Ruff analyzes available changed Python files and creates findings.
4. A user can request an AI explanation or proposed patch.
5. CodeSentry displays the patch for review.
6. A user can accept the patch for validation or reject it.
7. Validation results indicate what checks actually ran.

Accepting a patch for validation does **not** create a commit, branch, or push. AI output is a suggestion and requires human review.

## Prerequisites

- Git
- Docker and Docker Compose
- Node.js and npm for the frontend
- A GitHub account and a repository with a pull request for real GitHub testing
- A GitHub App with access to the test repository
- An API key for a compatible AI provider, if using real AI features

The backend README contains additional instructions for running the backend directly with Python.

## Local setup

Run commands from the project root unless a section says otherwise.

### 1. Configure the backend

For a new setup, copy the example file:

```bash
cp backend/.env.example backend/.env
```

If `backend/.env` already exists, edit it instead of overwriting it.

For a basic local setup, review the values in `backend/.env`. Keep the sandbox disabled while real validation is unfinished:

```env
SANDBOX_MODE=disabled
```

Do not commit `backend/.env`, API keys, GitHub private keys, or other secrets.

### 2. Start backend services

```bash
docker compose up -d --build
```

This starts PostgreSQL, Redis, the API, and the background worker. Database migrations run through the Compose migration service.

- API health: http://localhost:8000/health
- API documentation: http://localhost:8000/docs

A successful health response means the API is running; it does not prove every external integration has been tested.

### 3. Start the frontend

Open a separate terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open the local address printed by Vite. The port may differ if the default port is already in use.

### 4. Connect the frontend to the backend

Create `frontend/.env.local`:

```env
VITE_API_MODE=api
VITE_API_BASE_URL=http://localhost:8000
VITE_API_TOKEN=demo-token-change-me
```

For local demo authentication, `VITE_API_TOKEN` must match `DEMO_AUTH_TOKEN` in `backend/.env`. Restart Vite after changing this file.

**Demo authentication is for local development only.** A `VITE_` variable is exposed to the browser, so never put a GitHub token, GitHub private key, or AI API key in it.

If the frontend runs on a different port, add its origin to `CORS_ORIGINS` in `backend/.env` and recreate the API service.

## GitHub App configuration

For a read-only test:

1. Register a GitHub App.
2. Set repository permissions for **Contents** and **Pull requests** to read-only. GitHub may also require read-only metadata access.
3. Install the app on the selected test repository.
4. Generate a private key and store it outside the repository.
5. Configure the backend:

```env
GITHUB_ADAPTER=github-app
GITHUB_APP_ID=your_app_id
GITHUB_APP_PRIVATE_KEY_PATH=/run/secrets/github-app.pem
```

When using Docker, the key must be mounted read-only into the API and worker containers at the path configured above. A local `docker-compose.override.yml` can contain machine-specific mounts; keep that file out of Git.

The GitHub adapter has been exercised against a real test repository. Production user authentication and authorization need further work; the demo user must not be used as a production identity.

## AI provider configuration

The backend supports a mock provider and an OpenAI-compatible provider. Configure a real provider in `backend/.env`:

```env
AI_PROVIDER=openai-compatible
AI_MODEL=your_model_id
AI_BASE_URL=your_provider_base_url
AI_API_KEY=your_api_key
AI_TIMEOUT_SECONDS=120
```

Keep the API key on the server. Model availability, quotas, cost, and privacy terms depend on the provider and account. Provider errors and timeouts should be shown as failures rather than successful patch generation.

## Validation and safety

The project contains code for downloading a repository archive at a recorded commit, extracting it into a temporary workspace, and applying supported patches to existing files.

Before real validation is enabled, the project still needs:

- Integration tests for workspace preparation through the validation service.
- A dedicated, appropriately isolated execution environment.
- Reliable timeout and container cleanup.
- Review of archive and patch handling, including unsupported file operations.
- Accurate reporting for all check outcomes.

Until that work is complete:

```env
SANDBOX_MODE=disabled
```

Do not execute untrusted repository code on the API server. An ordinary Docker container alone is not a sufficient security boundary for hostile code.

## Running backend tests

Create the Python environment if needed:

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock.txt
```

Run tests with mock integrations:

```bash
env GITHUB_ADAPTER=mock AI_PROVIDER=mock AUTH_MODE=demo SANDBOX_MODE=simulated \
  .venv/bin/python -m pytest tests -q
```

These are local test settings. They do not require real GitHub or AI credentials.

## Known limitations

- Production authentication and per-user GitHub authorization need further work.
- Real validation execution is disabled.
- Workspace patch preparation currently supports modifications to existing files; additions, deletions, and renames need further work.
- The real-GitHub branch in the validation service needs an integration test.
- GitHub commits, pushes, branch creation, and merges are not implemented in CodeSentry.
- AI suggestions and passing checks do not guarantee that a patch is correct.

See [backend/README.md](backend/README.md) and
[docs/frontend-api-contract.md](docs/frontend-api-contract.md) for additional
backend and API details.