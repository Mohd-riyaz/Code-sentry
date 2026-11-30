"""Dependency container: builds adapters from settings.

One container per process (API) or per job (worker). Tests can rebuild it with
overridden adapters. All real/mock choices come from configuration and are
surfaced through /health so the UI can label what is simulated.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache
from typing import Any

from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, get_settings
from app.db.session import session_factory_for
from app.services.ai.base import LLMProvider
from app.services.ai.mock import MockLLMProvider
from app.services.ai.openai_compatible import OpenAICompatibleProvider
from app.services.ai.service import AIService
from app.services.analysis.base import Analyzer
from app.services.analysis.ruff_analyzer import RuffAnalyzer
from app.services.analysis.service import AnalysisService
from app.services.audit.service import AuditService
from app.services.findings import FindingService
from app.services.github.base import GitHubAdapter
from app.services.github.github_app import GitHubAppAdapter
from app.services.github.mock import MockGitHubAdapter
from app.services.patches.service import PatchService
from app.services.repositories import RepositoryService
from app.services.reviews import ReviewService
from app.services.users import UserService
from app.services.validation.sandbox.base import SandboxRunner
from app.services.validation.sandbox.disabled import DisabledSandboxRunner
from app.services.validation.sandbox.docker_sandbox import DockerSandboxRunner
from app.services.validation.sandbox.simulated import SimulatedSandboxRunner
from app.services.validation.service import ValidationService
from app.workers.queue import InlineTaskQueue, RQTaskQueue


def build_github_adapter(settings: Settings) -> GitHubAdapter:
    if settings.github_adapter == "github-app":
        settings.require_real_mode_ready()
        return GitHubAppAdapter(
            app_id=settings.github_app_id or "",
            private_key_path=settings.github_app_private_key_path or "",
            api_url=settings.github_api_url,
            request_timeout=settings.github_request_timeout_seconds,
            page_size=settings.github_page_size,
        )
    return MockGitHubAdapter()


def build_ai_provider(settings: Settings) -> LLMProvider | None:
    if settings.ai_provider == "disabled":
        return None
    if settings.ai_provider == "openai-compatible":
        settings.require_real_mode_ready()
        return OpenAICompatibleProvider(settings)
    return MockLLMProvider(settings)


def build_analyzer(settings: Settings) -> Analyzer:
    return RuffAnalyzer(settings)


def build_sandbox(settings: Settings) -> SandboxRunner:
    if settings.sandbox_mode == "docker":
        return DockerSandboxRunner(settings)
    if settings.sandbox_mode == "disabled":
        return DisabledSandboxRunner()
    return SimulatedSandboxRunner()


def build_queue(settings: Settings) -> RQTaskQueue | InlineTaskQueue:
    from app.workers.queue import build_queue as _build

    return _build(settings)


class Container:
    """Holds shared adapters; services are created per-request with a session."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.session_factory: sessionmaker = session_factory_for(settings)
        self.github: GitHubAdapter = build_github_adapter(settings)
        self.ai_provider: LLMProvider | None = build_ai_provider(settings)
        self.analyzer: Analyzer = build_analyzer(settings)
        self.sandbox: SandboxRunner = build_sandbox(settings)
        self.queue = build_queue(settings)
        if isinstance(self.queue, InlineTaskQueue):
            self.queue.bind(self)

    # --- per-session service factories -------------------------------------
    def repository_service(self, db) -> RepositoryService:
        return RepositoryService(db, self.github)

    def audit_service(self, db) -> AuditService:
        return AuditService(db)

    def ai_service(self, db) -> AIService:
        return AIService(db, self.ai_provider, self.settings, self.audit_service(db))

    def analysis_service(self, db) -> AnalysisService:
        return AnalysisService(
            db,
            self.github,
            self.analyzer,
            self.settings,
            ai_provider=self.ai_provider,
        )

    def review_service(self, db) -> ReviewService:
        return ReviewService(db, self)

    def finding_service(self, db) -> FindingService:
        return FindingService(db, self.repository_service(db), self.audit_service(db))

    def patch_service(self, db) -> PatchService:
        return PatchService(
            db,
            self.ai_service(db),
            self.audit_service(db),
            self.settings,
            self.repository_service(db),
        )

    def validation_service(self, db) -> ValidationService:
        return ValidationService(
            db, self.sandbox, self.audit_service(db), self.settings, self.repository_service(db)
        )

    def user_service(self, db) -> UserService:
        return UserService(db)

    def capability_report(self) -> dict[str, Any]:
        return {
            "authMode": self.settings.auth_mode,
            "githubAdapter": "mock" if self.github.is_mock else "github-app",
            "githubIsMock": self.github.is_mock,
            "aiProvider": self.ai_provider.name if self.ai_provider else "disabled",
            "aiIsMock": isinstance(self.ai_provider, MockLLMProvider),
            "analyzer": self.analyzer.name,
            "analyzerAvailable": self.analyzer.is_available(),
            "sandbox": self.sandbox.name,
            "sandboxIsSimulated": self.sandbox.is_simulated,
            "queueBackend": "inline" if isinstance(self.queue, InlineTaskQueue) else "rq",
            "githubWrites": "disabled",
        }


@lru_cache
def get_container() -> Container:
    return Container(get_settings())


def build_worker_container() -> Container:
    """Fresh container for an RQ worker job (reads the worker's environment)."""
    return Container(get_settings())


def override_container(app_state: Any, container: Container) -> None:
    app_state.container = container


def container_dependency(container: Container) -> Callable[[], Container]:
    def _get() -> Container:
        return container

    return _get
