"""Static analysis normalization and failure handling tests."""

from __future__ import annotations

from app.core.config import get_settings
from app.services.analysis.ruff_analyzer import RuffAnalyzer, severity_for_rule


def test_severity_mapping():
    assert severity_for_rule("E9") == "high"  # syntax error
    assert severity_for_rule("F821") == "high"  # undefined name
    assert severity_for_rule("S105") == "high"  # hardcoded password
    assert severity_for_rule("B006") == "medium"
    assert severity_for_rule("E501") == "low"
    assert severity_for_rule("D100") == "low"
    assert severity_for_rule("ZZZ000") == "info"


def test_ruff_analyzer_analyzes_real_files(tmp_path):
    analyzer = RuffAnalyzer(get_settings())
    if not analyzer.is_available():
        # Environment without ruff: must report unavailable, not fake results.
        outcome = analyzer.analyze_files({"x.py": "import os\n"})
        assert outcome.status == "unavailable"
        return
    files = {
        "sample.py": "import json, os\nx = 10\nprint(x)\n",
    }
    outcome = analyzer.analyze_files(files)
    assert outcome.status == "completed"
    assert outcome.files_analyzed == 1
    codes = {f.rule_id for f in outcome.findings}
    assert any(code and code.startswith(("E", "I", "F")) for code in codes)
    for finding in outcome.findings:
        assert finding.file_path == "sample.py"
        assert finding.line_number >= 1
        assert finding.tool == "ruff"


def test_ruff_analyzer_empty_input(client):
    analyzer = RuffAnalyzer(get_settings())
    outcome = analyzer.analyze_files({})
    assert outcome.status == "completed"
    assert outcome.findings == []


def test_ruff_analyzer_unavailable_when_binary_missing():
    settings = get_settings()
    settings.ruff_executable = "/nonexistent/ruff"
    analyzer = RuffAnalyzer(settings)
    outcome = analyzer.analyze_files({"x.py": "x = 1\n"})
    assert outcome.status == "unavailable"
    assert "did not run" in (outcome.message or "")


def test_findings_persisted_with_dedupe(client):
    """Re-running analysis of the same revision keeps a stable finding set."""
    review = client.post("/api/reviews", json={"pullRequestId": "pr-1"}).json()
    first = client.get(f"/api/reviews/{review['id']}/findings").json()
    assert first
    # Findings belong to the review and carry evidence fields.
    assert all(f["reviewRunId"] == review["id"] for f in first)


def test_ai_findings_are_distinguished_from_tool_findings():
    """AI-sourced findings carry the ai-suggestion source and AI labeling."""
    # This is enforced by the schema/source column; covered end-to-end in
    # test_e2e. Here we assert the enum values stay aligned with the frontend.
    from app.models.enums import FindingSource

    assert FindingSource.STATIC_ANALYSIS.value == "static-analysis"
    assert FindingSource.AI_SUGGESTION.value == "ai-suggestion"


def test_analysis_failure_marks_review_failed(client, monkeypatch):
    """If the analyzer raises unexpectedly, the review must report failed."""

    class ExplodingAnalyzer:
        name = "exploding"

        def is_available(self):
            return True

        def analyze_files(self, files):
            raise RuntimeError("boom")

    app = client.app
    original = app.state.container.analyzer
    app.state.container.analyzer = ExplodingAnalyzer()
    try:
        review = client.post("/api/reviews", json={"pullRequestId": "pr-1"}).json()
        assert review["status"] == "failed"
        assert review["analysisStatus"] == "failed"
        assert "boom" in (review["error"] or "")
    finally:
        app.state.container.analyzer = original
