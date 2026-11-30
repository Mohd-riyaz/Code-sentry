"""Validation execution tests: statuses, verification gating, sandbox modes."""

from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

import pytest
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

    required = [
        check_run
        for check_run in run["checkRuns"]
        if check_run["required"]
    ]

    assert required

    all_passed = all(
        check_run["status"] == "passed"
        for check_run in required
    )

    assert run["verified"] == (all_passed and not run["isSimulated"])

    # A simulated runner never executes the checks.
    assert run["verified"] is False


def test_overall_status_reflects_failures(client):
    patch, run = _validated_patch(client)
    statuses = {check_run["status"] for check_run in run["checkRuns"]}

    if "failed" in statuses:
        assert run["overallStatus"] == "failed"

        patch_response = client.get(f"/api/patches/{patch['id']}")
        assert patch_response.json()["status"] == "validation-failed"

    elif "timed-out" in statuses:
        assert run["overallStatus"] == "timed-out"


def test_unconfigured_checks_are_reported(client):
    patch, run = _validated_patch(client)

    build = next(
        check_run
        for check_run in run["checkRuns"]
        if check_run["checkId"] == "check-build"
    )

    assert build["status"] == "not-configured"


def test_validation_reruns_allowed_after_completion(client):
    patch, run = _validated_patch(client)

    response = client.post(f"/api/patches/{patch['id']}/validation")

    assert response.status_code == 202
    assert (
        response.json()["id"] != run["id"]
        or response.json()["status"] == "completed"
    )


def test_disabled_sandbox_reports_unavailable(app_factory):
    app = app_factory(SANDBOX_MODE="disabled")

    with TestClient(app) as client:
        client.headers.update(H1)

        review = client.post(
            "/api/reviews",
            json={"pullRequestId": "pr-1"},
        ).json()

        finding = client.get(
            f"/api/reviews/{review['id']}/findings"
        ).json()[0]

        patch = client.post(
            f"/api/findings/{finding['id']}/patches",
            json={},
        ).json()

        client.post(
            f"/api/patches/{patch['id']}/decision",
            json={"decision": "accept"},
        )

        run = client.post(
            f"/api/patches/{patch['id']}/validation"
        ).json()

        assert run["runner"] == "disabled"
        assert all(
            check_run["status"] == "unavailable"
            for check_run in run["checkRuns"]
        )
        assert run["overallStatus"] == "unavailable"
        assert run["verified"] is False


def test_docker_sandbox_runner_without_docker_reports_unavailable(monkeypatch):
    """The Docker runner reports unavailable when Docker is missing."""
    from app.core.config import get_settings
    from app.services.validation.sandbox.docker_sandbox import (
        DockerSandboxRunner,
    )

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
    """The simulated runner ignores workspace contents."""
    import tempfile
    from pathlib import Path

    runner = SimulatedSandboxRunner()

    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "bomb.py").write_text(
            "import os; os.system('echo pwned')"
        )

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


def test_validation_worker_records_unexpected_failure(monkeypatch):
    """An unexpected worker error must not leave a run looking successful."""
    from app.models.patch import Patch, ValidationRun
    from app.workers.jobs import execute_validation

    run = SimpleNamespace(
        id="validation-1",
        patch_id="patch-1",
        status="pending",
        overall_status="pending",
        verified=False,
        completed_at=None,
        message=None,
    )

    patch = SimpleNamespace(
        id="patch-1",
        validation_run_id="validation-1",
        status="validating",
    )

    class FakeDatabase:
        def get(self, model, record_id):
            if model is ValidationRun and record_id == run.id:
                return run

            if model is Patch and record_id == patch.id:
                return patch

            return None

    @contextmanager
    def fake_session_scope(factory):
        yield FakeDatabase()

    class FailingValidationService:
        def execute_validation(self, validation_run_id):
            raise RuntimeError(
                "Simulated workspace preparation failure"
            )

    container = SimpleNamespace(
        session_factory=object(),
        validation_service=lambda db: FailingValidationService(),
    )

    monkeypatch.setattr(
        "app.db.session.session_scope",
        fake_session_scope,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated workspace preparation failure",
    ):
        execute_validation("validation-1", container)

    assert run.status == "failed"
    assert run.overall_status == "unavailable"
    assert run.verified is False
    assert run.completed_at is not None
    assert "could not complete" in run.message.lower()
    assert patch.status == "validation-failed"

def test_validation_worker_records_failure_after_database_rollback(client):
    """A committed validation run is marked failed after its job rolls back."""
    from app.db.session import session_scope
    from app.models.patch import Patch, ValidationRun
    from app.workers.jobs import execute_validation

    patch_data, run_data = _validated_patch(client)
    container = client.app.state.container

    # Prepare a committed pending run, as an RQ worker would expect to find it.
    with session_scope(container.session_factory) as db:
        run = db.get(ValidationRun, run_data["id"])
        patch = db.get(Patch, patch_data["id"])

        assert run is not None
        assert patch is not None

        run.status = "pending"
        run.overall_status = "pending"
        run.verified = False
        run.completed_at = None
        run.message = None

        patch.status = "validating"
        patch.validation_run_id = run.id

    class FailingValidationService:
        def __init__(self, db):
            self.db = db

        def execute_validation(self, validation_run_id):
            run = self.db.get(ValidationRun, validation_run_id)
            assert run is not None

            # This change must be rolled back when the job raises.
            run.message = "uncommitted worker change"
            self.db.flush()

            raise RuntimeError("Simulated worker failure")

    failing_container = SimpleNamespace(
        session_factory=container.session_factory,
        validation_service=lambda db: FailingValidationService(db),
    )

    with pytest.raises(RuntimeError, match="Simulated worker failure"):
        execute_validation(run_data["id"], failing_container)

    # Open a fresh session to check what was actually committed.
    with session_scope(container.session_factory) as db:
        run = db.get(ValidationRun, run_data["id"])
        patch = db.get(Patch, patch_data["id"])

        assert run is not None
        assert patch is not None

        assert run.status == "failed"
        assert run.overall_status == "unavailable"
        assert run.verified is False
        assert run.completed_at is not None
        assert "could not complete" in run.message.lower()
        assert "uncommitted worker change" not in run.message
        assert patch.status == "validation-failed"
def test_inline_validation_failure_is_recorded(client, monkeypatch):
    """An inline worker failure must leave a failed, unverified run."""
    from app.services.validation.service import ValidationService

    review = start_review(client)
    finding = first_finding(client, review["id"])
    patch = create_patch(client, finding["id"])
    accept_patch(client, patch["id"])

    def fail_workspace(self, review_run_id, patch_record):
        raise RuntimeError("Simulated workspace failure")

    monkeypatch.setattr(
        ValidationService,
        "_build_workspace",
        fail_workspace,
    )

    response = client.post(f"/api/patches/{patch['id']}/validation")

    # The route reports that the background operation could not be scheduled
    # or completed. The persisted run should still show its failed state.
    assert response.status_code == 503

    result = client.get(f"/api/patches/{patch['id']}/validation")

    assert result.status_code == 200

    run = result.json()

    assert run["status"] == "failed"
    assert run["overallStatus"] == "unavailable"
    assert run["verified"] is False
def test_validation_records_the_worker_runner(client):
    from app.db.session import session_scope
    from app.models.patch import Patch, ValidationRun
    from app.workers.jobs import execute_validation

    patch_data, run_data = _validated_patch(client)
    container = client.app.state.container

    # Simulate an API-created run whose recorded runner differs from the
    # simulated runner that will execute the job.
    with session_scope(container.session_factory) as db:
        run = db.get(ValidationRun, run_data["id"])
        patch = db.get(Patch, patch_data["id"])

        assert run is not None
        assert patch is not None

        run.status = "pending"
        run.runner = "disabled"
        run.is_simulated = False
        run.completed_at = None

        patch.status = "validating"
        patch.validation_run_id = run.id

    execute_validation(run_data["id"], container)

    with session_scope(container.session_factory) as db:
        run = db.get(ValidationRun, run_data["id"])

        assert run is not None
        assert run.runner == "simulated"
        assert run.is_simulated is True
        assert run.verified is False

def test_passing_simulated_checks_keep_patch_accepted(client, monkeypatch):
    from app.services.validation.sandbox.base import CheckResult

    def passed_check(self, spec, workspace):
        return CheckResult(
            check_id=spec.check_id,
            status="passed",
            duration_ms=1,
            exit_code=0,
            output="[SIMULATED] Passed",
        )

    monkeypatch.setattr(
        SimulatedSandboxRunner,
        "run_check",
        passed_check,
    )

    patch, run = _validated_patch(client)

    assert run["overallStatus"] == "passed"
    assert run["isSimulated"] is True
    assert run["verified"] is False

    patch_response = client.get(f"/api/patches/{patch['id']}")
    assert patch_response.status_code == 200
    assert patch_response.json()["status"] == "accepted"