"""Health endpoints: API liveness and dependency checks."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

router = APIRouter(prefix="/health", tags=["health"])

VERSION = "0.1.0"


@router.get("")
def health(request: Request) -> dict[str, Any]:
    container = request.app.state.container
    settings = container.settings
    capabilities = container.capability_report()
    return {
        "status": "ok",
        "version": VERSION,
        "environment": settings.environment,
        "demoMode": settings.demo_mode_enabled,
        "notices": settings.validate_runtime_safety(),
        "capabilities": capabilities,
    }


@router.get("/dependencies")
def health_dependencies(request: Request, response: Response) -> dict[str, Any]:
    container = request.app.state.container
    components: dict[str, Any] = {}

    # Database
    try:
        db = container.session_factory()
        db.execute(text("SELECT 1"))
        db.close()
        components["database"] = {"status": "ok"}
    except Exception as exc:
        components["database"] = {"status": "error", "message": str(exc)[:200]}

    # Redis / queue
    if getattr(container.queue, "review_queue", None) is not None:
        try:
            container.queue.review_queue.connection.ping()
            components["redis"] = {"status": "ok"}
            components["queue"] = {"status": "ok", "backend": "rq"}
        except Exception as exc:
            components["redis"] = {"status": "error", "message": str(exc)[:200]}
            components["queue"] = {"status": "error", "backend": "rq"}
    else:
        components["redis"] = {
            "status": "skipped",
            "message": "queue backend is inline (no Redis configured)",
        }
        components["queue"] = {"status": "ok", "backend": "inline"}

    # Analyzer / sandbox availability (evidence for 'unavailable' states)
    components["analyzer"] = {
        "name": container.analyzer.name,
        "available": container.analyzer.is_available(),
    }
    components["sandbox"] = {
        "name": container.sandbox.name,
        "available": container.sandbox.is_available(),
    }

    degraded = any(c.get("status") == "error" for c in components.values() if isinstance(c, dict))
    if degraded:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "degraded" if degraded else "ok", "components": components}
