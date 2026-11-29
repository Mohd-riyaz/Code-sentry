"""Sandbox execution interface.

Implementations:
* ``simulated`` — deterministic fake results for demo mode (never executes code).
* ``docker``    — hardened container execution (opt-in; see README caveats:
  container isolation is NOT sufficient for hostile code; use a dedicated
  sandbox host for untrusted repositories).
* ``disabled``  — real execution unavailable; every check reports `unavailable`.

The runner receives a prepared workspace directory and a check command. It must
never receive application secrets, GitHub credentials, or host sockets.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CheckSpec:
    check_id: str
    name: str
    command: str | None
    category: str
    timeout_seconds: int
    required: bool
    config: dict
    # Stable key (e.g. patch id) so simulated results are deterministic per target.
    context_key: str = ""


@dataclass
class CheckResult:
    check_id: str
    status: str  # passed | failed | skipped | timed-out | not-configured | unavailable
    duration_ms: int | None = None
    exit_code: int | None = None
    output: str | None = None
    failure_reason: str | None = None


class SandboxRunner:
    """Interface for isolated check execution."""

    name: str = "sandbox"
    is_simulated: bool = False

    def is_available(self) -> bool:  # pragma: no cover - interface
        raise NotImplementedError

    def run_check(self, spec: CheckSpec, workspace) -> CheckResult:  # pragma: no cover - interface
        raise NotImplementedError
