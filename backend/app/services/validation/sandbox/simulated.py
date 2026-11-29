"""Simulated sandbox runner for demo mode.

NEVER executes repository code. Produces deterministic, clearly-labeled fake
results so the demo workflow can be exercised end to end. Determinism comes
from hashing (patch_id, check_id) so demos are reproducible.
"""

from __future__ import annotations

import hashlib
import time

from app.services.validation.sandbox.base import CheckResult, CheckSpec, SandboxRunner


class SimulatedSandboxRunner(SandboxRunner):
    name = "simulated"
    is_simulated = True

    def is_available(self) -> bool:
        return True

    def run_check(self, spec: CheckSpec, workspace) -> CheckResult:
        started = time.monotonic()
        seed = hashlib.sha1(f"{spec.context_key}|{spec.check_id}".encode()).hexdigest()
        bucket = int(seed[:2], 16) % 10  # deterministic 0..9
        duration_ms = max(1, int((time.monotonic() - started) * 1000) + 50 + bucket * 7)

        if spec.command is None:
            return CheckResult(
                check_id=spec.check_id,
                status="not-configured",
                duration_ms=duration_ms,
                output=f"Check '{spec.name}' has no command configured for this repository.",
                failure_reason="not_configured",
            )
        if bucket == 7:
            return CheckResult(
                check_id=spec.check_id,
                status="failed",
                exit_code=1,
                duration_ms=duration_ms,
                output=f"[SIMULATED] {spec.name} reported failures (deterministic demo result).",
                failure_reason="simulated_failure",
            )
        if bucket == 9:
            return CheckResult(
                check_id=spec.check_id,
                status="timed-out",
                duration_ms=spec.timeout_seconds * 1000,
                output=f"[SIMULATED] {spec.name} exceeded its {spec.timeout_seconds}s time limit.",
                failure_reason="timeout",
            )
        return CheckResult(
            check_id=spec.check_id,
            status="passed",
            exit_code=0,
            duration_ms=duration_ms,
            output=f"[SIMULATED] {spec.name} passed. No repository code was executed.",
        )
