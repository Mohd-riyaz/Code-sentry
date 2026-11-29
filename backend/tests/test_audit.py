"""Audit history and preference/session tests."""

from __future__ import annotations

from tests.conftest import (
    accept_patch,
    create_patch,
    first_finding,
    start_review,
)


def test_audit_events_record_full_workflow(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    patch = create_patch(client, finding["id"])
    accept_patch(client, patch["id"])
    client.post(f"/api/patches/{patch['id']}/validation")

    events = client.get(f"/api/reviews/{review['id']}/audit-events").json()
    actions = [e["action"] for e in events]
    assert actions[0] == "review_started"
    assert "patch_requested" in actions
    assert "patch_generated" in actions
    assert "patch_accepted" in actions
    assert "validation_started" in actions
    assert "validation_completed" in actions
    # Events are ordered by time ascending.
    timestamps = [e["timestamp"] for e in events]
    assert timestamps == sorted(timestamps)


def test_audit_events_include_actor_and_details(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    patch = create_patch(client, finding["id"])
    events = client.get(f"/api/reviews/{review['id']}/audit-events").json()
    generated = next(e for e in events if e["action"] == "patch_generated")
    assert generated["details"]["patchId"] == patch["id"]
    assert generated["details"]["aiGenerated"] is True
    requested = next(e for e in events if e["action"] == "patch_requested")
    assert requested["actor"] == "demo@codesentry.local"


def test_audit_event_details_record_revision(client):
    review = start_review(client)
    events = client.get(f"/api/reviews/{review['id']}/audit-events").json()
    started = next(e for e in events if e["action"] == "review_started")
    assert started["details"]["baseSha"] == review["baseSha"]
    assert started["details"]["headSha"] == review["headSha"]
    assert started["details"]["repository"]


def test_preferences_roundtrip(client):
    response = client.get("/api/me/preferences")
    assert response.status_code == 200
    original = response.json()
    updated = client.patch("/api/me/preferences", json={"theme": "light"}).json()
    assert updated["theme"] == "light"
    restored = client.patch("/api/me/preferences", json={"theme": original["theme"]}).json()
    assert restored["theme"] == original["theme"]


def test_preferences_validation(client):
    response = client.patch("/api/me/preferences", json={"theme": "neon"})
    assert response.status_code == 422


def test_session_state_roundtrip(client):
    review = start_review(client)
    finding = first_finding(client, review["id"])
    patch = create_patch(client, finding["id"])
    accept_patch(client, patch["id"])

    response = client.patch(
        "/api/me/session",
        json={"currentReviewRunId": review["id"], "acceptedPatchIds": [patch["id"]]},
    )
    assert response.status_code == 200
    state = response.json()
    assert state["currentReviewRunId"] == review["id"]
    assert state["acceptedPatchIds"] == [patch["id"]]

    reset = client.patch(
        "/api/me/session",
        json={"currentReviewRunId": None, "acceptedPatchIds": []},
    ).json()
    assert reset["acceptedPatchIds"] == []


def test_review_history_listing(client):
    start_review(client)
    start_review(client, pr_id="pr-2")
    response = client.get("/api/reviews", params={"limit": 50})
    assert response.status_code == 200
    ids = {r["id"] for r in response.json()}
    assert len(ids) >= 2
