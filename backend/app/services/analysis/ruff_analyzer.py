"""Ruff static-analysis runner.

Runs the real `ruff check` binary against a temporary directory of the
reviewed files. If ruff is not installed or fails to execute, the outcome is
`unavailable` — never a silent success.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from app.core.config import Settings
from app.services.analysis.base import AnalysisOutcome, Analyzer, RawFinding

# Heuristic severity mapping from Ruff rule prefixes. Ruff itself does not emit
# severities; this mapping is documented and intentionally conservative.
HIGH_RULE_PREFIXES = ("E9", "F4", "F6", "F8", "S", "BLE", "PTH", "TRY", "RUF")
MEDIUM_RULE_PREFIXES = ("B", "A", "C4", "DTZ", "EM", "EXE", "G", "ICN", "ISC", "T20")
LOW_RULE_PREFIXES = ("E", "W", "N", "D", "UP", "SIM", "RET", "ARG", "PLW", "Q")


def severity_for_rule(rule_id: str) -> str:
    prefix = rule_id.split(".")[0]
    for letters in (prefix[:1], prefix[:2], prefix[:3]):
        if letters.startswith(HIGH_RULE_PREFIXES):
            return "high"
    if any(prefix.startswith(p) for p in MEDIUM_RULE_PREFIXES):
        return "medium"
    if any(prefix.startswith(p) for p in LOW_RULE_PREFIXES):
        return "low"
    return "info"


class RuffAnalyzer(Analyzer):
    name = "ruff"

    def __init__(self, settings: Settings) -> None:
        self.executable = settings.ruff_executable
        self.select = settings.ruff_select
        self.timeout_seconds = settings.analysis_timeout_seconds
        self.max_findings = settings.max_findings_per_run

    def _candidate_executables(self) -> list[str]:
        venv_candidate = str(Path(sys.executable).parent / self.executable)
        return [self.executable, venv_candidate]

    def resolve_executable(self) -> str | None:
        for candidate in self._candidate_executables():
            resolved = shutil.which(candidate)
            if resolved:
                return resolved
        return None

    def is_available(self) -> bool:
        return self.resolve_executable() is not None

    def analyze_files(self, files: dict[str, str]) -> AnalysisOutcome:
        if not files:
            return AnalysisOutcome(
                status="completed",
                findings=[],
                message="No Python files in the reviewed changeset.",
                files_analyzed=0,
                files_requested=0,
            )
        executable = self.resolve_executable()
        if executable is None:
            return AnalysisOutcome(
                status="unavailable",
                findings=[],
                message=(
                    f"Ruff executable '{self.executable}' not found on this worker; "
                    "static analysis did not run."
                ),
                files_requested=len(files),
            )

        findings: list[RawFinding] = []
        errors: list[str] = []
        analyzed = 0
        with tempfile.TemporaryDirectory(prefix="codesentry-analysis-") as tmp:
            root = Path(tmp)
            staged: dict[str, Path] = {}
            for rel_path, content in files.items():
                target = root / rel_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
                staged[rel_path] = target

            try:
                proc = subprocess.run(
                    [
                        executable,
                        "check",
                        "--isolated",  # ignore ambient/user ruff config
                        "--select",
                        self.select,
                        "--output-format",
                        "json",
                        "--no-cache",
                        "--quiet",
                        ".",
                    ],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_seconds,
                )
            except subprocess.TimeoutExpired:
                return AnalysisOutcome(
                    status="failed",
                    message=f"Ruff timed out after {self.timeout_seconds}s.",
                    files_requested=len(files),
                )
            except OSError as exc:
                return AnalysisOutcome(
                    status="unavailable",
                    message=f"Ruff could not be executed: {exc}",
                    files_requested=len(files),
                )

            if proc.returncode not in (0, 1):  # 1 = findings present
                return AnalysisOutcome(
                    status="failed",
                    message=f"Ruff exited with code {proc.returncode}: {proc.stderr.strip()[:500]}",
                    files_requested=len(files),
                )

            try:
                records = json.loads(proc.stdout or "[]")
            except json.JSONDecodeError:
                return AnalysisOutcome(
                    status="failed",
                    message="Ruff produced malformed JSON output.",
                    files_requested=len(files),
                )

            rel_to_orig = {str(target.relative_to(root)): orig for orig, target in staged.items()}
            for record in records:
                reported = record.get("filename", "")
                # Ruff reports absolute paths; map back to the reviewed path.
                rel_path = os.path.relpath(reported, root) if os.path.isabs(reported) else reported
                original = rel_to_orig.get(rel_path, rel_path)
                code = record.get("code")
                message = record.get("message", "")
                line = record.get("location", {}).get("row")
                column = record.get("location", {}).get("column")
                snippet = None
                lines = (record.get("raw_source") or "").splitlines()
                if line and 1 <= line <= len(lines):
                    snippet = lines[line - 1]
                findings.append(
                    RawFinding(
                        tool="ruff",
                        rule_id=str(code) if code else None,
                        message=message,
                        file_path=original,
                        line_number=line,
                        column_number=column,
                        severity=severity_for_rule(str(code)) if code else "info",
                        snippet=snippet,
                        references=[f"https://docs.astral.sh/ruff/rules/{str(code).lower()}/"]
                        if code
                        else [],
                        rule_description=None,
                    )
                )
                analyzed = max(analyzed, len({f.file_path for f in findings}))
            if len(findings) > self.max_findings:
                findings = findings[: self.max_findings]
                errors.append(f"Findings truncated to {self.max_findings}.")

        message = "; ".join(errors) if errors else None
        return AnalysisOutcome(
            status="completed",
            findings=findings,
            message=message,
            files_analyzed=len(files),
            files_requested=len(files),
        )
