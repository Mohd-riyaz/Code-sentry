"""Test fixtures: isolated per-test SQLite database, inline queue, demo auth.

No test requires external credentials or services.
"""

from __future__ import annotations

import os
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

os.environ.setdefault("QUEUE_BACKEND", "inline")
os.environ.setdefault("AUTO_CREATE_SCHEMA", "1")
os.environ.setdefault("SEED_DEMO_DATA", "1")
os.environ.setdefault("AI_MOCK_FAILURE_MODE", "none")

from app.core.config import refresh_settings_cache  # noqa: E402
from app.main import create_app  # noqa: E402

DEMO_TOKEN = "demo-token-change-me"
H1 = {"Authorization": f"Bearer {DEMO_TOKEN}"}  # demo@codesentry.local
H2 = {"Authorization": f"Bearer {DEMO_TOKEN}", "X-Demo-User": "other@codesentry.local"}


@pytest.fixture
def app_factory(tmp_path):
    created: list[tuple[FastAPI, dict[str, str | None]]] = []

    def _make(**overrides: Any) -> FastAPI:
        env: dict[str, str] = {
            "QUEUE_BACKEND": "inline",
            "AUTO_CREATE_SCHEMA": "1",
            "SEED_DEMO_DATA": "1",
            "AI_MOCK_FAILURE_MODE": "none",
            "DATABASE_URL": f"sqlite:///{tmp_path}/codesentry-{len(created)}.db",
        }
        env.update({k: str(v) for k, v in overrides.items()})
        saved = {k: os.environ.get(k) for k in env}
        for key, value in env.items():
            os.environ[key] = value
        refresh_settings_cache()
        app = create_app()
        created.append((app, saved))
        return app

    yield _make

    for _app, saved in created:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    refresh_settings_cache()


@pytest.fixture
def client(app_factory) -> TestClient:
    app = app_factory()
    with TestClient(app) as test_client:
        test_client.headers.update(H1)
        yield test_client


@pytest.fixture
def other_client(client: TestClient) -> TestClient:
    """An independent client authenticated as the other demo user (no repo access)."""
    second = TestClient(client.app)
    second.headers.update(H2)
    yield second


# --- shared workflow helpers ------------------------------------------------
def start_review(client: TestClient, pr_id: str = "pr-1") -> dict:
    response = client.post("/api/reviews", json={"pullRequestId": pr_id})
    assert response.status_code == 201, response.text
    return response.json()


def first_finding(client: TestClient, review_id: str) -> dict:
    response = client.get(f"/api/reviews/{review_id}/findings")
    assert response.status_code == 200
    findings = response.json()
    assert findings, "expected at least one finding"
    return findings[0]


def create_patch(client: TestClient, finding_id: str, instruction: str | None = None) -> dict:
    payload = {"instruction": instruction} if instruction else {}
    response = client.post(f"/api/findings/{finding_id}/patches", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def accept_patch(client: TestClient, patch_id: str) -> dict:
    response = client.post(f"/api/patches/{patch_id}/decision", json={"decision": "accept"})
    assert response.status_code == 200, response.text
    return response.json()
