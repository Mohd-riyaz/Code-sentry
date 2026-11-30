"""Docker-based sandbox runner for trusted local development.

This runner uses restricted containers, but an ordinary Docker container is
not a sufficient security boundary for hostile repositories.

Important limitations:
* The runner needs access to a Docker CLI and daemon.
* Workspace paths must be visible to that daemon.
* The timeout-cleanup behavior still needs targeted tests.
* Do not enable this runner for untrusted repositories.
"""

from __future__ import annotations

import shutil
import subprocess
import time
import uuid
import os
from app.core.config import Settings
from app.services.validation.sandbox.base import (
    CheckResult,
    CheckSpec,
    SandboxRunner,
)


MAX_OUTPUT_CHARS = 8000


class DockerSandboxRunner(SandboxRunner):
    name = "docker"
    is_simulated = False

    def __init__(self, settings: Settings) -> None:
        self.local_host_uid = settings.sandbox_local_host_uid
        self.image = settings.sandbox_docker_image
        self.timeout_seconds = settings.sandbox_timeout_seconds
        self.memory_mb = settings.sandbox_memory_mb
        self.cpus = settings.sandbox_cpus
        self.pids_limit = settings.sandbox_pids_limit
        self.network_enabled = settings.sandbox_network_enabled

    def is_available(self) -> bool:
        """Check whether a Docker CLI is available on this worker."""
        return shutil.which("docker") is not None

    def run_check(self, spec: CheckSpec, workspace) -> CheckResult:
        """Run one configured check in a disposable Docker container."""
        if spec.command is None:
            return CheckResult(
                check_id=spec.check_id,
                status="not-configured",
                output=(
                    f"Check '{spec.name}' has no command configured "
                    "for this repository."
                ),
                failure_reason="not_configured",
            )

        if not self.is_available():
            return CheckResult(
                check_id=spec.check_id,
                status="unavailable",
                output=(
                    "Docker is not available on this worker; "
                    "real check execution is disabled."
                ),
                failure_reason="sandbox_unavailable",
            )
        container_user = "65534:65534"

        if self.local_host_uid:
            if not hasattr(os, "getuid") or not hasattr(os, "getgid"):
                return CheckResult(
                    check_id=spec.check_id,
                    status="unavailable",
                    output="Local host UID mode requires a Unix-like system.",
                    failure_reason="sandbox_configuration_error",
                )

            uid = os.getuid()
            gid = os.getgid()

            if uid == 0:
                return CheckResult(
                    check_id=spec.check_id,
                    status="unavailable",
                    output="Local host UID mode must not run as root.",
                    failure_reason="sandbox_configuration_error",
                )

            container_user = f"{uid}:{gid}"

        network = "bridge" if self.network_enabled else "none"

        # A unique name lets us explicitly remove this container on timeout.
        container_name = f"codesentry-check-{uuid.uuid4().hex}"

        cmd = [
            "docker",
            "run",
            "--name",
            container_name,
            "--rm",
            "--network",
            network,
            "--user",
            container_user,
            "--read-only",
            "--memory",
            f"{self.memory_mb}m",
            "--cpus",
            str(self.cpus),
            "--pids-limit",
            str(self.pids_limit),
            "--security-opt",
            "no-new-privileges",
            "--cap-drop",
            "ALL",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--workdir",
            "/workspace",
            "-v",
            f"{workspace}:/workspace:ro",
            self.image,
            "/bin/sh",
            "-c",
            spec.command,
        ]

        started = time.monotonic()

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=spec.timeout_seconds,
                env={},
                check=False,
            )

        except subprocess.TimeoutExpired:
            duration_ms = int((time.monotonic() - started) * 1000)

            try:
                cleanup = subprocess.run(
                    ["docker", "rm", "-f", container_name],
                    capture_output=True,
                    text=True,
                    timeout=15,
                    env={},
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                return CheckResult(
                    check_id=spec.check_id,
                    status="unavailable",
                    duration_ms=duration_ms,
                    output=(
                        "The check timed out, and container cleanup "
                        "could not be confirmed."
                    ),
                    failure_reason="sandbox_cleanup_error",
                )

            if cleanup.returncode != 0:
                return CheckResult(
                    check_id=spec.check_id,
                    status="unavailable",
                    duration_ms=duration_ms,
                    output=(
                        "The check timed out, but Docker did not confirm "
                        "that the container was removed."
                    ),
                    failure_reason="sandbox_cleanup_error",
                )

            return CheckResult(
                check_id=spec.check_id,
                status="timed-out",
                duration_ms=duration_ms,
                output=(
                    f"Check exceeded its {spec.timeout_seconds}s limit. "
                    "The container was removed."
                ),
                failure_reason="timeout",
            )

        except OSError as exc:
            return CheckResult(
                check_id=spec.check_id,
                status="unavailable",
                output=f"Sandbox execution failed to start: {exc}",
                failure_reason="sandbox_error",
            )

        duration_ms = int((time.monotonic() - started) * 1000)

        output = (
            (proc.stdout or "") + (proc.stderr or "")
        )[:MAX_OUTPUT_CHARS]

        status = "passed" if proc.returncode == 0 else "failed"

        return CheckResult(
            check_id=spec.check_id,
            status=status,
            duration_ms=duration_ms,
            exit_code=proc.returncode,
            output=output or None,
            failure_reason=(
                None if proc.returncode == 0 else "non_zero_exit"
            ),
        )