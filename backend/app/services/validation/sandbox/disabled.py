"""Disabled sandbox runner: real execution is unavailable by configuration.

Every check reports `unavailable` with an actionable message. Never fakes a
passing result.
"""

from __future__ import annotations

from app.services.validation.sandbox.base import CheckResult, CheckSpec, SandboxRunner


class DisabledSandboxRunner(SandboxRunner):
    name = "disabled"
    is_simulated = False

    def is_available(self) -> bool:
        return False

    def run_check(self, spec: CheckSpec, workspace) -> CheckResult:
        return CheckResult(
            check_id=spec.check_id,
            status="unavailable",
            output=(
                "Real check execution is disabled on this deployment "
                "(SANDBOX_MODE=disabled). Configure a hardened sandbox to run checks."
            ),
            failure_reason="sandbox_disabled",
        )
