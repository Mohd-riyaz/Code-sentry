"""Development-only GitHub App login and callback routes.

These routes are disabled by default and limited to local testing.
They are not ready for production use.
"""

from __future__ import annotations

import redis
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db_dep
from app.core.errors import UnauthorizedError
from app.services.github.oauth import create_authorization_request
from app.services.github.oauth_attempts import (
    ATTEMPT_TTL_SECONDS,
    OAuthAttemptStore,
)
from app.services.github.oauth_exchange import (
    OAuthExchangeError,
    exchange_authorization_code,
)
from app.services.github.user_identity import (
    GitHubIdentityError,
    get_github_user_identity,
)
from app.services.github.user_lookup import get_or_create_github_user
from app.services.github.user_sessions import (
    MAX_SESSION_SECONDS,
    GitHubSessionStore,
)


router = APIRouter(tags=["github-login"])

BINDING_COOKIE_NAME = "codesentry_oauth_binding"
SESSION_COOKIE_NAME = "codesentry_session"

CALLBACK_PATH = "/api/auth/github/callback"
LOCAL_CALLBACK_URL = "http://localhost:8000/api/auth/github/callback"
LOCAL_FRONTEND_URL = "http://localhost:5174/"


def _check_local_configuration(request: Request):
    settings = request.app.state.settings

    if (
        settings.environment != "local"
        or settings.auth_mode != "github-session"
        or not settings.github_login_test_enabled
    ):
        raise HTTPException(status_code=404, detail="Not found")

    if (
        not settings.github_client_id
        or not settings.github_client_secret
        or not settings.session_encryption_key
        or settings.github_user_callback_url != LOCAL_CALLBACK_URL
    ):
        raise HTTPException(
            status_code=503,
            detail="GitHub login test configuration is incomplete.",
        )

    return settings


def _error_response(message: str, status_code: int) -> JSONResponse:
    response = JSONResponse(
        status_code=status_code,
        content={"error": {"message": message}},
    )
    response.delete_cookie(
        key=BINDING_COOKIE_NAME,
        path=CALLBACK_PATH,
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@router.get("/api/auth/github/login")
def start_github_login(request: Request) -> RedirectResponse:
    settings = _check_local_configuration(request)

    authorization = create_authorization_request(
        settings.github_client_id,
        settings.github_user_callback_url,
    )

    client = None

    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=5,
            socket_timeout=5,
        )

        browser_binding = OAuthAttemptStore(client).create(authorization)

    except redis.exceptions.RedisError:
        raise HTTPException(
            status_code=503,
            detail="Login attempt storage is unavailable.",
        ) from None

    finally:
        if client is not None:
            client.close()

    response = RedirectResponse(authorization.url, status_code=302)

    response.set_cookie(
        key=BINDING_COOKIE_NAME,
        value=browser_binding,
        max_age=ATTEMPT_TTL_SECONDS,
        path=CALLBACK_PATH,
        httponly=True,
        secure=False,
        samesite="lax",
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"

    return response


@router.get("/api/auth/github/callback")
def github_login_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    db: Session = Depends(get_db_dep),
):
    settings = _check_local_configuration(request)

    browser_binding = request.cookies.get(BINDING_COOKIE_NAME)

    if not code or not state or not browser_binding:
        return _error_response(
            "GitHub login could not be completed.",
            400,
        )

    client = None

    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=5,
            socket_timeout=5,
        )

        attempts = OAuthAttemptStore(client)
        code_verifier = attempts.consume(state, browser_binding)

        if code_verifier is None:
            return _error_response(
                "The login attempt is invalid, expired, or already used.",
                400,
            )

        token = exchange_authorization_code(
            client_id=settings.github_client_id,
            client_secret=settings.github_client_secret,
            callback_url=settings.github_user_callback_url,
            code=code,
            code_verifier=code_verifier,
            timeout_seconds=settings.github_request_timeout_seconds,
        )

        identity = get_github_user_identity(
            token.access_token,
            timeout_seconds=settings.github_request_timeout_seconds,
        )

        # The identity was verified with GitHub immediately above.
        get_or_create_github_user(db, identity)

        sessions = GitHubSessionStore(
            client,
            settings.session_encryption_key,
        )

        session_id = sessions.create(
            identity.github_user_id,
            token,
        )

        if token.expires_in is None:
            cookie_ttl = MAX_SESSION_SECONDS
        else:
            cookie_ttl = min(token.expires_in, MAX_SESSION_SECONDS)

        response = RedirectResponse(
            LOCAL_FRONTEND_URL,
            status_code=302,
        )

        response.set_cookie(
            key=SESSION_COOKIE_NAME,
            value=session_id,
            max_age=cookie_ttl,
            path="/",
            httponly=True,
            secure=False,
            samesite="lax",
        )

        response.delete_cookie(
            key=BINDING_COOKIE_NAME,
            path=CALLBACK_PATH,
            httponly=True,
            samesite="lax",
        )

        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response

    except redis.exceptions.RedisError:
        return _error_response(
            "GitHub session storage is unavailable.",
            503,
        )

    except OAuthExchangeError:
        return _error_response(
            "GitHub authorization could not be completed.",
            502,
        )

    except GitHubIdentityError:
        return _error_response(
            "GitHub user identity could not be verified.",
            502,
        )

    except UnauthorizedError:
        return _error_response(
            "This GitHub account is not authorized for CodeSentry.",
            403,
        )

    except ValueError:
        return _error_response(
            "GitHub session configuration is invalid.",
            503,
        )

    finally:
        if client is not None:
            client.close()
@router.post("/api/auth/github/logout", status_code=204)
def github_logout(request: Request) -> Response:
    """Revoke the local test session and clear its browser cookie."""
    settings = _check_local_configuration(request)
    session_id = request.cookies.get(SESSION_COOKIE_NAME)

    client = None

    try:
        if session_id:
            client = redis.Redis.from_url(
                settings.redis_url,
                socket_connect_timeout=5,
                socket_timeout=5,
            )

            sessions = GitHubSessionStore(
                client,
                settings.session_encryption_key,
            )
            sessions.revoke(session_id)

    except redis.exceptions.RedisError:
        raise HTTPException(
            status_code=503,
            detail="GitHub session storage is unavailable.",
        ) from None

    except ValueError:
        raise HTTPException(
            status_code=503,
            detail="GitHub session configuration is invalid.",
        ) from None

    finally:
        if client is not None:
            client.close()

    response = Response(status_code=204)

    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
    )

    response.headers["Cache-Control"] = "no-store"
    return response