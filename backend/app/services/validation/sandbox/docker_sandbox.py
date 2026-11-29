"""Docker-based sandbox runner (opt-in, hardened defaults).

Hardening applied to every container:
* ``--network none`` (no outbound network by default)
* ``--user`` non-root (65534:nogroup)
* read-only root filesystem, writable tmpfs at /tmp only
* ``--memory`` / ``--cpus`` / ``--pids-limit`` caps
* ``--security-opt no-new-privileges``
* no environment variables injected (no secrets, no credentials)
* no host Docker socket mounted; disposable container per check

SECURITY CAVEAT (documented in the README): an ordinary Docker container is not
a sufficient security boundary for hostile code. Use this runner only for
repositories you control, and prefer a dedicated sandbox host (gVisor/Firecracker
or similar) for untrusted code.
"""

from __future__ import annotations

import shutil
import subprocess
import time

from app.core.config import Settings
from app.services.validation.sandbox.base import CheckResult, CheckSpec, SandboxRunner

MAX_OUTPUT_CHARS = 8000


class DockerSandboxRunner(SandboxRunner):
    name = "docker"
    is_simulated = False

    def __init__(self, settings: Settings) -> None:
        self.image = settings.sandbox_docker_image
        self.timeout_seconds = settings.sandbox_timeout_seconds
        self.memory_mb = settings.sandbox_memory_mb
        self.cpus = settings.sandbox_cpus
        self.pids_limit = settings.sandbox_pids_limit
        self.network_enabled = settings.sandbox_network_enabled

    def is_available(self) -> bool:
        return shutil.which("docker") is not None

    def run_check(self, spec: CheckSpec, workspace) -> CheckResult:
        if spec.command is None:
            return CheckResult(
                check_id=spec.check_id,
                status="not-configured",
                output=f"Check '{spec.name}' has no command configured for this repository.",
                failure_reason="not_configured",
            )
        if not self.is_available():
            return CheckResult(
                check_id=spec.check_id,
                status="unavailable",
                output="Docker is not available on this worker; real check execution is disabled.",
                failure_reason="sandbox_unavailable",
            )

        network = "bridge" if self.network_enabled else "none"
        cmd = [
            "docker",
            "run",
            "--rm",
            "--network",
            network,
            "--user",
            "65534:65534",
            "--read-only",
            "--memory",
            f"{self.memory_mb}m",
            "--cpus",
            str(self.cpus),
            "--pids-limit",
            str(self.pids_limit),
            "--security-opt",
            "no-new-privileges",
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
                env={},  # no secrets, no credentials, no host env
            )
        except subprocess.TimeoutExpired:
            duration_ms = int((time.monotonic() - started) * 1000)
            return CheckResult(
                check_id=spec.check_id,
                status="timed-out",
                duration_ms=duration_ms,
                output=f"Check exceeded its {spec.timeout_seconds}s limit and was terminated.",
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
        output = ((proc.stdout or "") + (proc.stderr or ""))[:MAX_OUTPUT_CHARS]
        status = "passed" if proc.returncode == 0 else "failed"
        return CheckResult(
            check_id=spec.check_id,
            status=status,
            duration_ms=duration_ms,
            exit_code=proc.returncode,
            output=output or None,
            failure_reason=None if proc.returncode == 0 else "non_zero_exit",
        )
