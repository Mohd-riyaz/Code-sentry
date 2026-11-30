"""Tests for AI pull request review validation."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from app.services.ai.base import LLMBadResponseError, LLMResponse
from app.services.ai.pr_review import generate_pr_review


class FakeProvider:
    name = "test"

    def __init__(self, payload):
        self.payload = payload
        self.calls = 0

    def complete(self, system_prompt, user_prompt):
        self.calls += 1
        return LLMResponse(
            text=json.dumps(self.payload),
            provider=self.name,
            model="test-model",
        )


def snapshot():
    return SimpleNamespace(
        path="example.py",
        content="value = 1\nresult = value + 2\n",
        content_truncated=False,
        diff="@@ -1,1 +1,2 @@\n value = 1\n+result = value + 2",
        change_type="modified",
    )


def finding(line=2):
    return {
        "file_path": "example.py",
        "line_number": line,
        "severity": "medium",
        "title": "Example issue",
        "description": "An example explanation.",
        "suggestion": "Consider a different value.",
    }


def test_accepts_finding_on_added_line():
    provider = FakeProvider({"findings": [finding()]})

    results = generate_pr_review(provider, [snapshot()])

    assert provider.calls == 1
    assert len(results) == 1
    assert results[0].file_path == "example.py"
    assert results[0].line_number == 2


def test_rejects_finding_on_unchanged_line():
    provider = FakeProvider({"findings": [finding(line=1)]})

    with pytest.raises(LLMBadResponseError, match="added line"):
        generate_pr_review(provider, [snapshot()])


def test_rejects_missing_diff_without_calling_provider():
    provider = FakeProvider({"findings": []})
    file_snapshot = snapshot()
    file_snapshot.diff = None

    with pytest.raises(LLMBadResponseError, match="complete content and diff"):
        generate_pr_review(provider, [file_snapshot])

    assert provider.calls == 0


def test_rejects_incomplete_diff():
    provider = FakeProvider({"findings": []})
    file_snapshot = snapshot()
    file_snapshot.diff = "@@ -1,1 +1,2 @@\n value = 1"

    with pytest.raises(LLMBadResponseError, match="incomplete"):
        generate_pr_review(provider, [file_snapshot])

    assert provider.calls == 0