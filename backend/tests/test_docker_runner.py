"""Tests for Docker runner timeout cleanup."""

from __future__ import annotations

import subprocess

from app.core.config import Settings
from app.services.validation.sandbox.base import CheckSpec
from app.services.validation.sandbox.docker_sandbox import DockerSandboxRunner


def make_runner() -> DockerSandboxRunner:
    settings = Settings(
        _env_file=None,
        sandbox_docker_image="codesentry-runner:local",
        sandbox_network_enabled=False,
    )
    return DockerSandboxRunner(settings)


def make_spec() -> CheckSpec:
    return CheckSpec(
        check_id="timeout-test",
        name="Timeout test",
        command="sleep 60",
        category="custom",
        timeout_seconds=2,
        required=True,
        config={},
    )


def test_timeout_removes_named_container(monkeypatch, tmp_path):
    runner = make_runner()
    monkeypatch.setattr(runner, "is_available", lambda: True)

    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)

        if command[1] == "run":
            raise subprocess.TimeoutExpired(command, timeout=2)

        assert command[1:3] == ["rm", "-f"]
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(
        "app.services.validation.sandbox.docker_sandbox.subprocess.run",
        fake_run,
    )

    result = runner.run_check(make_spec(), tmp_path)

    assert result.status == "timed-out"
    assert result.failure_reason == "timeout"

    run_command = calls[0]
    container_name = run_command[run_command.index("--name") + 1]

    assert "--cap-drop" in run_command
    assert calls[1] == ["docker", "rm", "-f", container_name]


def test_timeout_reports_unavailable_if_cleanup_fails(monkeypatch, tmp_path):
    runner = make_runner()
    monkeypatch.setattr(runner, "is_available", lambda: True)

    def fake_run(command, **kwargs):
        if command[1] == "run":
            raise subprocess.TimeoutExpired(command, timeout=2)

        return subprocess.CompletedProcess(
            command,
            1,
            "",
            "Docker cleanup failed",
        )

    monkeypatch.setattr(
        "app.services.validation.sandbox.docker_sandbox.subprocess.run",
        fake_run,
    )

    result = runner.run_check(make_spec(), tmp_path)

    assert result.status == "unavailable"
    assert result.failure_reason == "sandbox_cleanup_error"
    assert "could not" in result.output.lower() or "did not confirm" in result.output.lower()
def test_local_host_uid_is_passed_to_docker(monkeypatch, tmp_path):
    runner = make_runner()
    runner.local_host_uid = True

    monkeypatch.setattr(runner, "is_available", lambda: True)
    monkeypatch.setattr(
        "app.services.validation.sandbox.docker_sandbox.os.getuid",
        lambda: 1000,
    )
    monkeypatch.setattr(
        "app.services.validation.sandbox.docker_sandbox.os.getgid",
        lambda: 1000,
    )

    commands = []

    def fake_run(command, **kwargs):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, "passed", "")

    monkeypatch.setattr(
        "app.services.validation.sandbox.docker_sandbox.subprocess.run",
        fake_run,
    )

    result = runner.run_check(make_spec(), tmp_path)

    assert result.status == "passed"

    command = commands[0]
    user_index = command.index("--user")

    assert command[user_index + 1] == "1000:1000"