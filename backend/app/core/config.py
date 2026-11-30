"""Application configuration loaded from environment variables.

All secrets are read from the environment (or a local .env file that is NOT
committed). Placeholders live in `.env.example`. No secret value is ever
returned by the API: settings objects must not be serialized into responses.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- application -------------------------------------------------------
    app_name: str = "CodeSentry API"
    environment: Literal["local", "development", "staging", "production"] = "local"
    debug: bool = False
    api_prefix: str = "/api"
    log_level: str = "INFO"

    # --- persistence -------------------------------------------------------
    database_url: str = "postgresql+psycopg://codesentry:codesentry@localhost:5432/codesentry"
    db_echo: bool = False
    # Convenience for scratch environments: create tables on startup instead of
    # running Alembic. Alembic remains the canonical mechanism.
    auto_create_schema: bool = False
    seed_demo_data: bool = True

    # --- queue / workers ---------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"
    queue_backend: Literal["rq", "inline"] = "rq"
    review_queue_name: str = "reviews"
    validation_queue_name: str = "validation"
    job_timeout_seconds: int = 600

    # --- authentication ----------------------------------------------------
    # `demo` mode is an explicit development/demo authentication mode: every
    # request is treated as a seeded demo user. It is NOT production-ready and
    # must never be used with real GitHub installations.
    auth_mode: Literal["demo", "github", "github-session"] = "demo"
    demo_auth_token: str = "demo-token-change-me"
    demo_default_user_email: str = "demo@codesentry.local"
    # GitHub App user-access-token verification (real mode). Requires an
    # external OAuth/App setup; see README before enabling.
    github_api_url: str = "https://api.github.com"
    session_encryption_key: str | None = Field(default=None, repr=False)

    # --- GitHub adapter ----------------------------------------------------
    github_adapter: Literal["mock", "github-app"] = "mock"
    github_app_id: str | None = None
    github_app_private_key_path: str | None = None
    github_app_webhook_secret: str | None = None

        # GitHub App user sign-in. The secret stays server-side.
    github_client_id: str | None = None
    github_client_secret: str | None = Field(default=None, repr=False)
    github_user_callback_url: str | None = None
    github_login_test_enabled: bool = False

    github_request_timeout_seconds: float = 20.0
    github_page_size: int = 50

    # --- static analysis ---------------------------------------------------
    ruff_executable: str = "ruff"
    # Explicit, isolated rule selection so results do not depend on ambient config.
    ruff_select: str = "E4,E7,E9,F,B,S"
    analysis_timeout_seconds: int = 60
    max_findings_per_run: int = 500
    max_file_snapshot_bytes: int = 400_000

    # --- AI provider -------------------------------------------------------
    ai_provider: Literal["mock", "openai-compatible", "disabled"] = "mock"
    ai_model: str = "codesentry-mock-1"
    ai_base_url: str | None = None
    ai_api_key: str | None = None
    ai_timeout_seconds: float = 30.0
    ai_max_context_chars: int = 12_000
    ai_max_patch_chars: int = 20_000
    # Deterministic failure knobs for the mock provider (used by tests to
    # exercise malformed/timeout/error handling without network access).
    ai_mock_failure_mode: Literal["none", "malformed", "timeout", "error", "oversized"] = "none"

    # --- patch limits ------------------------------------------------------
    max_patch_bytes: int = 200_000
    max_patch_files: int = 40

    # --- sandbox / validation ---------------------------------------------
    # `simulated` = clearly labeled fake results for demo mode.
    # `docker`    = hardened, opt-in container execution (see README caveats).
    # `disabled`  = real execution unavailable; checks report `unavailable`.
    sandbox_mode: Literal["simulated", "docker", "disabled"] = "simulated"
    sandbox_local_host_uid: bool = False
    sandbox_docker_image: str = "python:3.12-slim"
    sandbox_timeout_seconds: int = 120
    sandbox_memory_mb: int = 512
    sandbox_cpus: float = 1.0
    sandbox_pids_limit: int = 128
    # Outbound network is disabled by default and must stay disabled unless a
    # separate network policy exists.
    sandbox_network_enabled: bool = False

    # --- HTTP --------------------------------------------------------------
    cors_origins: str | list[str] = "http://localhost:5173,http://127.0.0.1:5173"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return self.cors_origins if isinstance(self.cors_origins, list) else []

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def demo_mode_enabled(self) -> bool:
        return self.auth_mode == "demo" or self.github_adapter == "mock" or self.sandbox_mode == "simulated"

    def validate_runtime_safety(self) -> list[str]:
        """Return human-readable warnings about unsafe/limited configuration."""
        warnings: list[str] = []
        if self.auth_mode == "demo":
            warnings.append(
                "AUTH_MODE=demo: development/demo authentication only — every caller is a seeded demo user."
            )
        if self.github_adapter == "mock":
            warnings.append("GITHUB_ADAPTER=mock: repository data is synthetic, not real GitHub data.")
        if self.sandbox_mode == "simulated":
            warnings.append("SANDBOX_MODE=simulated: validation results are simulated, nothing is executed.")
        if self.sandbox_mode == "docker":
            warnings.append(
                "SANDBOX_MODE=docker: container isolation is not a sufficient security boundary for "
                "hostile code; use a dedicated hardened sandbox host for untrusted repositories."
            )
        if self.ai_provider == "disabled":
            warnings.append("AI_PROVIDER=disabled: AI explanation/patch endpoints report unavailable.")
        return warnings

    def require_real_mode_ready(self) -> None:
        """Raise if real (non-demo) integrations are selected but not configured."""
        missing: list[str] = []
        if self.github_adapter == "github-app":
            if not self.github_app_id:
                missing.append("GITHUB_APP_ID")
            if not self.github_app_private_key_path or not Path(self.github_app_private_key_path).exists():
                missing.append("GITHUB_APP_PRIVATE_KEY_PATH")
        if self.ai_provider == "openai-compatible":
            if not self.ai_base_url:
                missing.append("AI_BASE_URL")
            if not self.ai_api_key:
                missing.append("AI_API_KEY")
        if missing:
            raise RuntimeError(
                "Real integration mode selected but required configuration is missing: "
                + ", ".join(missing)
                + ". Set the variables or switch back to the mock/demo adapters."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()


def refresh_settings_cache() -> Settings:
    """Rebuild the cached settings (used by tests to re-read env vars)."""
    get_settings.cache_clear()
    return get_settings()


def env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}
