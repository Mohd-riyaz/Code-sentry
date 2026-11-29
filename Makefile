.PHONY: help install migrate api worker test lint fmt compose-up compose-down compose-logs

help:
	@echo "CodeSentry backend targets:"
	@echo "  make install     Install backend dependencies into backend/.venv"
	@echo "  make migrate     Run Alembic migrations (needs DATABASE_URL)"
	@echo "  make api         Run the API locally (Redis-free inline queue by default)"
	@echo "  make worker      Run the RQ worker (needs Redis)"
	@echo "  make test        Run the test suite"
	@echo "  make lint        Run ruff check + format check"
	@echo "  make fmt         Auto-format with ruff"
	@echo "  make compose-up  Start db, redis, migrations, api, worker"

install:
	cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.lock.txt

migrate:
	cd backend && .venv/bin/alembic upgrade head

api:
	cd backend && QUEUE_BACKEND=inline SEED_DEMO_DATA=true .venv/bin/uvicorn app.main:app --reload --port 8000

worker:
	cd backend && .venv/bin/python -m app.workers.rq_worker

test:
	cd backend && .venv/bin/python -m pytest tests -q

lint:
	cd backend && .venv/bin/ruff check app tests migrations && .venv/bin/ruff format --check app tests migrations

fmt:
	cd backend && .venv/bin/ruff check --fix app tests migrations && .venv/bin/ruff format app tests migrations

compose-up:
	docker compose up --build

compose-down:
	docker compose down

compose-logs:
	docker compose logs -f api worker
