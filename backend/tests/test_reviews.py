"""Review run tests: SHA binding, statuses, analysis evidence, progress."""

from __future__ import annotations

from tests.conftest import (
    H1,
    first_finding,
    start_review,
)


def test_review_records_exact_requested_shas(client):
    review = start_review(client)
    assert review["baseSha"] == "a1b2c3d4e5f6789012345678901234567890abcd"
    assert review["headSha"] == "f1e2d3c4b5a697889012345678901234567890ab"
    assert review["prNumber"] == 247
    assert review["status"] == "completed"
    assert review["triggeredBy"] == "demo@codesentry.local"


def test_review_accepts_explicit_sha_override(client):
    response = client.post(
        "/api/reviews",
        json={
            "pullRequestId": "pr-1",
            "baseSha": "0123456789abcdef0123456789abcdef01234567",
            "headSha": "abcdef0123456789abcdef0123456789abcdef01",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["baseSha"] == "0123456789abcdef0123456789abcdef01234567"
    assert body["headSha"] == "abcdef0123456789abcdef0123456789abcdef01"


def test_review_rejects_invalid_sha(client):
    response = client.post(
        "/api/reviews",
        json={"pullRequestId": "pr-1", "headSha": "not-a-sha!"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_review_of_unknown_pr_is_404(client):
    response = client.post("/api/reviews", json={"pullRequestId": "pr-nope"})
    assert response.status_code == 404


def test_review_records_analysis_evidence(client):
    """Record Ruff findings and report unavailable AI review separately."""
    review = start_review(client)

    assert review["analysisStatus"] in (
        "completed",
        "partial",
        "unavailable",
    )

    if review["analysisStatus"] == "unavailable":
        # The static analyzer must not be presented as successful.
        assert "not found" in (review["analysisMessage"] or "").lower()

    else:
        # Ruff is installed in the development test environment and the
        # seeded mock files contain detectable findings.
        assert review["findingsCount"] > 0

        findings = client.get(
            f"/api/reviews/{review['id']}/findings"
        ).json()

        assert any(
            finding["source"] == "static-analysis"
            and finding["sourceTool"] == "ruff"
            for finding in findings
        )

        if review["analysisStatus"] == "partial":
            assert "AI review unavailable" in (
                review["analysisMessage"] or ""
            )

def test_findings_are_normalized_with_evidence(client):
    review = start_review(client)
    findings = client.get(f"/api/reviews/{review['id']}/findings").json()
    assert findings
    for finding in findings:
        assert finding["source"] == "static-analysis"
        assert finding["sourceTool"] == "ruff"
        assert finding["severity"] in ("critical", "high", "medium", "low", "info")
        assert finding["filePath"]
        assert finding["reviewRunId"] == review["id"]


def test_finding_detail_includes_context_and_evidence(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    detail = client.get(f"/api/findings/{finding['id']}").json()
    assert detail["evidence"]["ruleId"]
    assert detail["evidence"]["references"]
    assert isinstance(detail["context"]["highlightedLine"], str)


def test_finding_filters(client):
    review = start_review(client)
    all_findings = client.get(f"/api/reviews/{review['id']}/findings").json()
    by_severity = client.get(f"/api/reviews/{review['id']}/findings", params={"severity": "info"}).json()
    assert all(f["severity"] == "info" for f in by_severity)
    assert len(by_severity) < len(all_findings) or all(f["severity"] == "info" for f in all_findings)


def test_finding_status_update_and_audit(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    response = client.patch(f"/api/findings/{finding['id']}", json={"status": "dismissed"})
    assert response.status_code == 200
    assert response.json()["status"] == "dismissed"
    events = client.get(f"/api/reviews/{review['id']}/audit-events").json()
    assert any(e["action"] == "finding_dismissed" for e in events)


def test_finding_status_validation(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    response = client.patch(f"/api/findings/{finding['id']}", json={"status": "bogus"})
    assert response.status_code == 422


def test_review_list_endpoint(client):
    start_review(client)
    response = client.get("/api/reviews")
    assert response.status_code == 200
    assert len(response.json()) >= 1
    assert response.headers["X-Total-Count"] >= "1"


def test_cancel_review(client, app_factory):
    # Cancel only applies to queued/running reviews; with the inline queue the
    # review finishes immediately, so cancelling a completed one must 409.
    review = start_review(client)
    response = client.post(f"/api/reviews/{review['id']}/cancel")
    assert response.status_code == 409


def test_analyzer_unavailable_is_reported_not_faked(client, app_factory):
    app = app_factory(RUFF_EXECUTABLE="/nonexistent/ruff-binary")
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        c.headers.update(H1)
        review = c.post("/api/reviews", json={"pullRequestId": "pr-1"}).json()
        assert review["analysisStatus"] == "unavailable"
        assert "static analysis did not run" in (review["analysisMessage"] or "")
        assert review["findingsCount"] == 0
