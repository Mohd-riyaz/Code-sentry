"""Patch management tests: unsafe paths, malformed diffs, revision mismatch, decisions."""

from __future__ import annotations

import pytest

from app.core.errors import ValidationError
from app.services.patches.diff import apply_diff, diff_stats, parse_unified_diff, validate_paths
from tests.conftest import (
    accept_patch,
    create_patch,
    first_finding,
    start_review,
)


# --- diff engine unit tests --------------------------------------------------
def test_validate_paths_rejects_traversal():
    with pytest.raises(ValidationError):
        validate_paths(["../secrets.py"])
    with pytest.raises(ValidationError):
        validate_paths(["a/../../b.py"])
    with pytest.raises(ValidationError):
        validate_paths(["/etc/passwd"])
    with pytest.raises(ValidationError):
        validate_paths(["C:\\Windows\\system32\\x.py"])
    with pytest.raises(ValidationError):
        validate_paths(["a\x00b.py"])


def test_validate_paths_rejects_out_of_scope_files():
    with pytest.raises(ValidationError) as excinfo:
        validate_paths(["other.py"], allowed={"src/app.py"})
    assert "not part of the reviewed revision" in str(excinfo.value)


def test_parse_diff_rejects_malformed_input():
    with pytest.raises(ValidationError):
        parse_unified_diff("")
    with pytest.raises(ValidationError):
        parse_unified_diff("not a diff at all")
    with pytest.raises(ValidationError):
        parse_unified_diff("--- a/x.py\n+++ b/x.py\n@@ broken @@\n-x\n+y\n")
    with pytest.raises(ValidationError):
        parse_unified_diff("--- a/x.py\n+++ b/x.py\n")  # no hunks


def test_apply_diff_roundtrip():
    content = "line1\nline2\nline3\n"
    diff_text = "--- a/f.py\n+++ b/f.py\n@@ -2,1 +2,2 @@\n line2\n+line2b\n"
    parsed = parse_unified_diff(diff_text)
    result = apply_diff(content, parsed.files[0])
    assert result == "line1\nline2\nline2b\nline3\n"


def test_apply_diff_context_mismatch_raises():
    content = "line1\nline2\nline3\n"
    diff_text = "--- a/f.py\n+++ b/f.py\n@@ -2,1 +2,2 @@\n wrong-context\n+x\n"
    parsed = parse_unified_diff(diff_text)
    with pytest.raises(ValidationError) as excinfo:
        apply_diff(content, parsed.files[0])
    assert "does not apply cleanly" in str(excinfo.value)


def test_diff_stats():
    assert diff_stats("+a\n-b\n c\n+d\n") == (2, 1)


# --- API-level patch tests ---------------------------------------------------
def _patch_for(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    return review, create_patch(client, finding["id"])


def test_patch_stores_exact_diff_and_revision(client):
    review, patch = _patch_for(client)
    assert patch["baseSha"] == review["baseSha"]
    assert patch["headSha"] == review["headSha"]
    assert patch["reviewRunId"] == review["id"]
    assert patch["unifiedDiff"]
    assert patch["applicable"] is True
    assert patch["status"] == "pending"


def test_patch_rejects_out_of_scope_paths(client):
    """A provider returning a patch for a file outside the revision is rejected."""
    from app.services.ai.base import LLMProvider, LLMResponse

    class EvilProvider(LLMProvider):
        name = "evil"
        model = "evil-1"

        def complete(self, system_prompt, user_prompt):
            diff = "--- a/evil.py\n+++ b/evil.py\n@@ -1,1 +1,2 @@\n x\n+import os\n"
            return LLMResponse(text=diff, provider=self.name, model=self.model)

    review = start_review(client)
    finding = first_finding(client, review["id"])
    original = client.app.state.container.ai_provider
    client.app.state.container.ai_provider = EvilProvider()
    try:
        response = client.post(f"/api/findings/{finding['id']}/patches", json={})
    finally:
        client.app.state.container.ai_provider = original
    assert response.status_code == 422
    assert "not part of the reviewed revision" in response.json()["error"]["message"]
    assert client.get(f"/api/findings/{finding['id']}/patches").json() == []


def test_patch_decision_accept_and_reject(client):
    review, patch = _patch_for(client)
    accepted = accept_patch(client, patch["id"])
    assert accepted["status"] == "accepted"
    assert accepted["decidedBy"] == "demo@codesentry.local"
    assert accepted["decidedAt"]

    review2, patch2 = _patch_for(client)
    rejected = client.post(
        f"/api/patches/{patch2['id']}/decision", json={"decision": "reject", "reason": "no"}
    ).json()
    assert rejected["status"] == "rejected"
    assert rejected["decisionReason"] == "no"


def test_patch_decision_is_single_use(client):
    review, patch = _patch_for(client)
    accept_patch(client, patch["id"])
    response = client.post(f"/api/patches/{patch['id']}/decision", json={"decision": "reject"})
    assert response.status_code == 409


def test_patch_decision_requires_valid_value(client):
    review, patch = _patch_for(client)
    response = client.post(f"/api/patches/{patch['id']}/decision", json={"decision": "merge"})
    assert response.status_code == 422


def test_accepting_patch_performs_no_github_write(client, monkeypatch):
    """Accepting a patch must not call any GitHub write operation."""
    review, patch = _patch_for(client)
    adapter = client.app.state.container.github
    # The mock adapter exposes no write methods at all.
    for name in (
        "create_commit",
        "push",
        "create_branch",
        "merge",
        "create_pull_request",
        "create_comment",
    ):
        assert not hasattr(adapter, name), f"adapter must not expose write method {name}"
    accepted = accept_patch(client, patch["id"])
    assert accepted["status"] == "accepted"
    # The audit trail explicitly records that no write happened.
    events = client.get(f"/api/reviews/{review['id']}/audit-events").json()
    accept_events = [e for e in events if e["action"] == "patch_accepted"]
    assert accept_events
    assert accept_events[-1]["details"]["githubWritePerformed"] is False


def test_github_write_execution_is_disabled(client):
    review, patch = _patch_for(client)
    accept_patch(client, patch["id"])
    request = client.post(
        f"/api/patches/{patch['id']}/github-writes",
        json={"action": "create_pr", "targetBranch": "patch-branch"},
    )
    assert request.status_code == 201
    approval = request.json()
    assert approval["writeDisabled"] is True
    assert approval["status"] == "pending_approval"
    assert approval["targetBranch"] == "patch-branch"
    assert approval["baseSha"] == patch["baseSha"]

    # Execution must always refuse.
    executed = client.post(f"/api/github-writes/{approval['id']}/execute")
    assert executed.status_code == 501
    assert executed.json()["error"]["code"] == "github_write_disabled"


def test_github_write_self_approval_rejected(client, other_client):
    review, patch = _patch_for(client)
    accept_patch(client, patch["id"])
    approval = client.post(f"/api/patches/{patch['id']}/github-writes", json={"action": "create_pr"}).json()
    # The requester cannot approve their own write.
    response = client.post(f"/api/github-writes/{approval['id']}/approve")
    assert response.status_code == 409
def test_patch_hunk_with_omitted_counts_defaults_to_one():
    from app.services.patches.diff import apply_diff, parse_unified_diff

    patch = """\
--- a/example.py
+++ b/example.py
@@ -1 +1 @@
-old_value = 1
+new_value = 2
"""

    parsed = parse_unified_diff(patch)

    assert parsed.files[0].hunks[0].old_count == 1
    assert parsed.files[0].hunks[0].new_count == 1
    assert apply_diff("old_value = 1\n", parsed.files[0]) == "new_value = 2\n"