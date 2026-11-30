"""CodeSentry FastAPI application factory."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from app.api.routes import review_publish as review_publish_routes
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    auth as auth_routes,
)
from app.api.routes import (
    findings as findings_routes,
)
from app.api.routes import (
    github_writes as github_writes_routes,
)
from app.api.routes import (
    health as health_routes,
)
from app.api.routes import (
    patches as patches_routes,
)
from app.api.routes import (
    repositories as repositories_routes,
)
from app.api.routes import (
    reviews as reviews_routes,
)
from app.api.routes import (
    validations as validations_routes,
)
from app.api.routes import github_login as github_login_routes
from app.core.config import get_settings
from app.core.container import Container
from app.core.errors import install_error_handlers
from app.core.security import get_identity_provider
from app.db.base import Base
from app.services.seed import seed_demo_data

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    if settings.environment == "production":
        # Refuse to boot a production deployment in demo/demo-auth mode.
        if settings.auth_mode == "demo":
            raise RuntimeError(
                "AUTH_MODE=demo is not allowed with ENVIRONMENT=production. "
                "Configure real authentication before deploying."
            )
    if (
        settings.environment == "production"
        and settings.auth_mode == "github-session"
    ):
        raise RuntimeError(
            "AUTH_MODE=github-session is not ready for production. "
            "Complete and audit authentication and authorization first."
        )
    settings.require_real_mode_ready()

    container = Container(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if settings.auto_create_schema:
            from app.db.session import get_engine

            Base.metadata.create_all(bind=get_engine(settings.database_url))
        if settings.seed_demo_data and settings.github_adapter == "mock":
            db = container.session_factory()
            try:
                seed_demo_data(db, container.github)
                db.commit()
            except Exception:
                db.rollback()
                logger.exception("Demo seeding failed")
                raise
            finally:
                db.close()
        for notice in settings.validate_runtime_safety():
            logger.warning("%s", notice)
        yield

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "CodeSentry backend — AI-assisted code review and repair platform. "
            "Evidence-first workflow: review runs record the exact revision, patches record the "
            "exact diff, and validation records which checks actually ran."
        ),
        lifespan=lifespan,
    )

    app.state.settings = settings
    app.state.container = container
    app.state.identity_provider = get_identity_provider(settings)
    if (
        settings.auth_mode == "github-session"
        and "*" in settings.cors_origin_list
    ):
        raise RuntimeError(
            "Wildcard CORS origins are not allowed for session authentication."
        )
    @app.middleware("http")
    async def check_session_request_origin(request: Request, call_next):
        """Reject unsafe cookie-authenticated requests from unknown origins."""
        if (
            settings.auth_mode == "github-session"
            and request.method not in ("GET", "HEAD", "OPTIONS")
        ):
            origin = request.headers.get("origin")

            if not origin or origin not in settings.cors_origin_list:
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "csrf_origin_denied",
                            "message": "Request origin is not allowed.",
                        }
                    },
                )

        return await call_next(request)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=settings.auth_mode == "github-session",
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Demo-User"],
        expose_headers=["X-Total-Count"],
    )

    install_error_handlers(app)
    app.include_router(review_publish_routes.router)
    app.include_router(health_routes.router)
    app.include_router(auth_routes.router)
    app.include_router(repositories_routes.router)
    app.include_router(reviews_routes.router)
    app.include_router(findings_routes.router)
    app.include_router(patches_routes.router)
    app.include_router(validations_routes.router)
    app.include_router(validations_routes.audit_router)
    app.include_router(github_writes_routes.router)
    app.include_router(github_login_routes.router)
    return app


app = create_app()
