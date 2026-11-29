"""Static analysis interface and result types."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RawFinding:
    tool: str
    rule_id: str | None
    message: str
    file_path: str
    line_number: int | None
    column_number: int | None
    severity: str
    snippet: str | None = None
    references: list[str] = field(default_factory=list)
    rule_description: str | None = None


@dataclass
class AnalysisOutcome:
    """Result of running an analyzer.

    status:
      completed   — analyzer ran and produced results (possibly zero findings)
      partial     — analyzer ran but some files could not be analyzed
      unavailable — analyzer could not run (missing binary, environment)
      failed      — analyzer ran and errored
    """

    status: str
    findings: list[RawFinding] = field(default_factory=list)
    message: str | None = None
    files_analyzed: int = 0
    files_requested: int = 0


class Analyzer:
    """Interface for static-analysis tools."""

    name: str = "analyzer"

    def is_available(self) -> bool:  # pragma: no cover - interface
        raise NotImplementedError

    def analyze_files(self, files: dict[str, str]) -> AnalysisOutcome:  # pragma: no cover - interface
        """Analyze in-memory files mapping path -> content."""
        raise NotImplementedError
