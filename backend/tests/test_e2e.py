"""End-to-end demo flow using only mock services, plus health checks."""

from __future__ import annotations

from tests.conftest import (
    accept_patch,
    create_patch,
)


def test_health_reports_capabilities(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["demoMode"] is True
    capabilities = body["capabilities"]
    assert capabilities["githubIsMock"] is True
    assert capabilities["sandboxIsSimulated"] is True
    assert capabilities["githubWrites"] == "disabled"
    # Notices must make the demo/mock state explicit.
    assert any("mock" in n.lower() for n in body["notices"])
    assert any("demo" in n.lower() for n in body["notices"])


def test_health_dependencies(client):
    response = client.get("/health/dependencies")
    assert response.status_code in (200, 503)
    components = response.json()["components"]
    assert components["database"]["status"] == "ok"
    assert components["queue"]["status"] == "ok"
    assert components["sandbox"]["name"] == "simulated"


def test_full_demo_workflow_end_to_end(client):
    """Browse → review → findings → explanation → patch → accept → validate → audit."""
    # 1. repositories
    repos = client.get("/api/repositories").json()
    assert len(repos) == 4

    # 2. pull requests
    prs = client.get("/api/repositories/repo-1/pull-requests").json()
    assert prs

    # 3. review run (records exact SHAs)
    review = client.post("/api/reviews", json={"pullRequestId": prs[0]["id"]}).json()
    assert review["baseSha"] == prs[0]["baseSha"]
    assert review["headSha"] == prs[0]["headSha"]
    assert review["status"] in ("completed", "failed")

    # 4. findings
    findings = client.get(f"/api/reviews/{review['id']}/findings").json()
    assert findings, "expected findings from the analyzed demo repository"

    # 5. AI explanation
    finding = findings[0]
    explanation = client.post(f"/api/findings/{finding['id']}/explanation").json()
    assert explanation["isAiGenerated"] is True

    # 6. patch proposal
    patch = create_patch(client, finding["id"])
    assert patch["applicable"] is True

    # 7. accept (validation only — no GitHub write)
    accepted = accept_patch(client, patch["id"])
    assert accepted["status"] == "accepted"

    # 8. validation
    run = client.post(f"/api/patches/{patch['id']}/validation").json()
    assert run["status"] == "completed"
    assert run["isSimulated"] is True

    # 9. results and audit trail
    checks = client.get(f"/api/patches/{patch['id']}/checks").json()
    assert checks
    audit = client.get(f"/api/reviews/{review['id']}/audit-events").json()
    assert {e["action"] for e in audit} >= {
        "review_started",
        "patch_requested",
        "patch_generated",
        "patch_accepted",
        "validation_started",
        "validation_completed",
    }


def test_e2e_flow_is_repeatable(client):
    """A second review of the same PR produces an independent, complete record."""
    first = client.post("/api/reviews", json={"pullRequestId": "pr-2"}).json()
    second = client.post("/api/reviews", json={"pullRequestId": "pr-2"}).json()
    assert first["id"] != second["id"]
    assert first["headSha"] == second["headSha"]
    for review_id in (first["id"], second["id"]):
        assert client.get(f"/api/reviews/{review_id}/audit-events").status_code == 200


def test_openapi_document_is_served(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    for expected in (
        "/health",
        "/api/repositories",
        "/api/repositories/{repository_id}/pull-requests",
        "/api/repositories/{repository_id}/pull-requests/{pr_number}",
        "/api/reviews",
        "/api/reviews/{review_id}",
        "/api/reviews/{review_id}/findings",
        "/api/findings/{finding_id}/explanation",
        "/api/reviews/{review_id}/patches",
        "/api/patches/{patch_id}",
        "/api/patches/{patch_id}/decision",
        "/api/patches/{patch_id}/validation",
        "/api/patches/{patch_id}/checks",
        "/api/reviews/{review_id}/audit-events",
    ):
        assert expected in paths, f"missing documented path: {expected}"


def test_error_envelope_is_consistent(client):
    response = client.get("/api/repositories/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert set(body["error"].keys()) == {"code", "message", "details"}
