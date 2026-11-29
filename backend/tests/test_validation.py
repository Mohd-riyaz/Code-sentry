"""Validation execution tests: statuses, verification gating, sandbox modes."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.services.validation.sandbox.base import CheckSpec
from app.services.validation.sandbox.simulated import SimulatedSandboxRunner
from tests.conftest import (
    H1,
    accept_patch,
    create_patch,
    first_finding,
    start_review,
)


def _validated_patch(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    patch = create_patch(client, finding["id"])
    accept_patch(client, patch["id"])
    response = client.post(f"/api/patches/{patch['id']}/validation")
    assert response.status_code == 202, response.text
    return patch, response.json()


def test_validation_requires_accepted_patch(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    patch = create_patch(client, finding["id"])
    response = client.post(f"/api/patches/{patch['id']}/validation")
    assert response.status_code == 409


def test_validation_results_are_simulated_and_labeled(client):
    patch, run = _validated_patch(client)
    assert run["isSimulated"] is True
    assert run["runner"] == "simulated"
    assert run["status"] == "completed"
    assert run["checkRuns"]
    for check_run in run["checkRuns"]:
        assert check_run["status"] in (
            "passed",
            "failed",
            "skipped",
            "timed-out",
            "not-configured",
            "unavailable",
        )
        assert check_run["isSimulated"] is True


def test_verified_requires_all_required_checks_passed(client):
    patch, run = _validated_patch(client)
    required = [cr for cr in run["checkRuns"] if cr["required"]]
    assert required
    all_passed = all(cr["status"] == "passed" for cr in required)
    assert run["verified"] == (all_passed and not run["isSimulated"])
    # With the simulated runner, nothing was really executed: never verified.
    assert run["verified"] is False


def test_overall_status_reflects_failures(client):
    patch, run = _validated_patch(client)
    statuses = {cr["status"] for cr in run["checkRuns"]}
    if "failed" in statuses:
        assert run["overallStatus"] == "failed"
        assert client.get(f"/api/patches/{patch['id']}").json()["status"] == "validation-failed"
    elif "timed-out" in statuses:
        assert run["overallStatus"] == "timed-out"


def test_unconfigured_checks_are_reported(client):
    patch, run = _validated_patch(client)
    build = next(cr for cr in run["checkRuns"] if cr["checkId"] == "check-build")
    assert build["status"] == "not-configured"  # no command configured


def test_validation_reruns_allowed_after_completion(client):
    patch, run = _validated_patch(client)
    response = client.post(f"/api/patches/{patch['id']}/validation")
    assert response.status_code == 202
    assert response.json()["id"] != run["id"] or response.json()["status"] == "completed"


def test_disabled_sandbox_reports_unavailable(app_factory):
    app = app_factory(SANDBOX_MODE="disabled")
    with TestClient(app) as c:
        c.headers.update(H1)
        review = c.post("/api/reviews", json={"pullRequestId": "pr-1"}).json()
        finding = c.get(f"/api/reviews/{review['id']}/findings").json()[0]
        patch = c.post(f"/api/findings/{finding['id']}/patches", json={}).json()
        c.post(f"/api/patches/{patch['id']}/decision", json={"decision": "accept"})
        run = c.post(f"/api/patches/{patch['id']}/validation").json()
        assert run["runner"] == "disabled"
        assert all(cr["status"] == "unavailable" for cr in run["checkRuns"])
        assert run["overallStatus"] == "unavailable"
        assert run["verified"] is False


def test_docker_sandbox_runner_without_docker_reports_unavailable(monkeypatch):
    """The docker runner degrades to `unavailable` when docker is missing."""
    from app.core.config import get_settings
    from app.services.validation.sandbox.docker_sandbox import DockerSandboxRunner

    runner = DockerSandboxRunner(get_settings())
    monkeypatch.setattr(runner, "is_available", lambda: False)
    result = runner.run_check(
        CheckSpec(
            check_id="x",
            name="X",
            command="true",
            category="custom",
            timeout_seconds=5,
            required=True,
            config={},
        ),
        workspace=".",
    )
    assert result.status == "unavailable"
    assert "disabled" in (result.output or "").lower()


def test_simulated_runner_determinism():
    runner = SimulatedSandboxRunner()
    spec = CheckSpec(
        check_id="check-ruff",
        name="Ruff",
        command="ruff check .",
        category="lint",
        timeout_seconds=10,
        required=True,
        config={},
        context_key="patch-1",
    )
    first = runner.run_check(spec, workspace=".")
    second = runner.run_check(spec, workspace=".")
    assert first.status == second.status


def test_simulated_runner_never_executes_code(client):
    """The simulated runner ignores workspace contents entirely."""
    import tempfile
    from pathlib import Path

    runner = SimulatedSandboxRunner()
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "bomb.py").write_text("import os; os.system('echo pwned')")
        spec = CheckSpec(
            check_id="c",
            name="C",
            command="cat bomb.py",
            category="custom",
            timeout_seconds=5,
            required=True,
            config={},
            context_key="p",
        )
        result = runner.run_check(spec, workspace=tmp)
        assert "[SIMULATED]" in (result.output or "")
        assert "pwned" not in (result.output or "")
