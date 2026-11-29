# CodeSentry

AI-assisted code review and repair platform.

- `frontend/` — existing React + TypeScript + Vite UI (unchanged design; mock
  mode is still the default).
- `backend/` — FastAPI modular monolith: GitHub/PR review, Ruff static
  analysis, AI explanations and patch proposals, patch decisions, sandboxed
  validation, and an evidence/audit trail.
- `docs/frontend-api-contract.md` — endpoint + type mapping for the frontend.

## Quick start (Docker Compose)

```bash
cp backend/.env.example backend/.env
docker compose up --build
```

- API + Swagger UI: http://localhost:8000/docs
- Frontend (separate terminal):

```bash
cd frontend
npm ci
npm run dev          # mock mode at http://localhost:5173
```

To run the UI against the backend, create `frontend/.env.local`:

```bash
VITE_API_MODE=api
VITE_API_BASE_URL=http://localhost:8000
VITE_API_TOKEN=demo-token-change-me
```

## Tests

```bash
cd backend && .venv/bin/python -m pytest tests -q     # 87 tests
cd frontend && npm run build
```

See [backend/README.md](backend/README.md) for environment variables,
migrations, demo-mode limitations, GitHub App setup, AI provider configuration,
sandbox security requirements, and known limitations.
!!!!!!!!!!!!
