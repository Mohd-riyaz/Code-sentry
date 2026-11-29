"""AI service: explanation and patch proposals with strict validation.

Guarantees:
* Only bounded, necessary context is sent to the provider.
* Repository content is fenced as untrusted data (see prompts.py).
* Provider output is validated with Pydantic schemas before it is persisted.
* Every AI artifact is labeled as AI-generated and never presented as a
  confirmed defect or a verified fix.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import (
    PayloadTooLargeError,
    ServiceUnavailableError,
    UpstreamError,
    UpstreamTimeoutError,
)
from app.models.review import AiInvocation, Finding
from app.services.ai.base import LLMBadResponseError, LLMError, LLMProvider, LLMTimeoutError
from app.services.ai.prompts import (
    SYSTEM_EXPLAIN,
    SYSTEM_PATCH,
    FindingContext,
    build_explanation_prompt,
    build_patch_prompt,
)
from app.services.audit.service import AuditService
from app.services.repositories import new_id

DIFF_HEADER_RE = re.compile(r"^--- (?:a/)?(.+?)\t?.*$", re.MULTILINE)


class PatchProposal(BaseModel):
    """Validated provider output for a patch request."""

    unified_diff: str
    file_paths: list[str] = Field(default_factory=list)


class ExplanationOutput(BaseModel):
    explanation: str = Field(min_length=1, max_length=20_000)


class AIService:
    def __init__(
        self,
        db: Session,
        provider: LLMProvider | None,
        settings: Settings,
        audit: AuditService,
    ) -> None:
        self.db = db
        self.provider = provider
        self.settings = settings
        self.audit = audit

    @property
    def enabled(self) -> bool:
        return self.provider is not None

    def _record_invocation(
        self,
        *,
        kind: str,
        finding: Finding,
        provider_name: str,
        model: str,
        status: str,
        error: str | None = None,
        latency_ms: int | None = None,
        context_chars: int = 0,
    ) -> AiInvocation:
        invocation = AiInvocation(
            id=new_id("ai"),
            review_run_id=finding.review_run_id,
            finding_id=finding.id,
            kind=kind,
            provider=provider_name,
            model=model,
            status=status,
            error=error,
            latency_ms=latency_ms,
            context_chars=context_chars,
        )
        self.db.add(invocation)
        self.db.flush()
        return invocation

    def _finding_context(self, finding: Finding, file_content: str | None) -> FindingContext:
        return FindingContext(
            title=finding.title,
            description=finding.description,
            severity=finding.severity,
            source_tool=finding.source_tool,
            rule_id=finding.rule_id,
            file_path=finding.file_path,
            line_number=finding.line_number,
            code_snippet=finding.code_snippet,
            file_content=file_content,
        )

    # --- explanation -------------------------------------------------------
    def explain_finding(self, finding: Finding, file_content: str | None) -> str:
        if not self.enabled:
            raise ServiceUnavailableError(
                "AI provider is disabled (AI_PROVIDER=disabled); explanation is unavailable."
            )
        provider = self.provider
        assert provider is not None
        ctx = self._finding_context(finding, file_content)
        user_prompt = build_explanation_prompt(ctx, self.settings.ai_max_context_chars)
        try:
            response = provider.complete(SYSTEM_EXPLAIN, user_prompt)
            validated = ExplanationOutput(explanation=response.text)
        except LLMTimeoutError as exc:
            self._record_invocation(
                kind="explanation",
                finding=finding,
                provider_name=provider.name,
                model=response_model(provider),
                status="timeout",
                error=str(exc),
                context_chars=len(user_prompt),
            )
            raise UpstreamTimeoutError(f"AI provider timed out: {exc}") from exc
        except LLMBadResponseError as exc:
            self._record_invocation(
                kind="explanation",
                finding=finding,
                provider_name=provider.name,
                model=response_model(provider),
                status="failed",
                error=str(exc),
                context_chars=len(user_prompt),
            )
            raise UpstreamError(f"AI provider returned an unusable response: {exc}") from exc
        except LLMError as exc:
            self._record_invocation(
                kind="explanation",
                finding=finding,
                provider_name=provider.name,
                model=response_model(provider),
                status="failed",
                error=str(exc),
                context_chars=len(user_prompt),
            )
            raise UpstreamError(f"AI provider failed: {exc}") from exc
        except ValidationError as exc:
            self._record_invocation(
                kind="explanation",
                finding=finding,
                provider_name=provider.name,
                model=response_model(provider),
                status="failed",
                error=str(exc),
                context_chars=len(user_prompt),
            )
            raise UpstreamError("AI explanation failed output validation.") from exc

        self._record_invocation(
            kind="explanation",
            finding=finding,
            provider_name=provider.name,
            model=response_model(provider),
            status="succeeded",
            latency_ms=response.latency_ms,
            context_chars=len(user_prompt),
        )
        finding.ai_explanation = validated.explanation
        finding.ai_explanation_at = datetime.now(UTC)
        self.db.flush()
        return validated.explanation

    # --- patch proposal ----------------------------------------------------
    def propose_patch(
        self, finding: Finding, file_content: str | None, instruction: str | None
    ) -> PatchProposal:
        if not self.enabled:
            raise ServiceUnavailableError(
                "AI provider is disabled (AI_PROVIDER=disabled); patch generation is unavailable."
            )
        provider = self.provider
        assert provider is not None
        ctx = self._finding_context(finding, file_content)
        user_prompt = build_patch_prompt(ctx, instruction, self.settings.ai_max_context_chars)
        try:
            response = provider.complete(SYSTEM_PATCH, user_prompt)
        except LLMTimeoutError as exc:
            self._record_invocation(
                kind="patch",
                finding=finding,
                provider_name=provider.name,
                model=response_model(provider),
                status="timeout",
                error=str(exc),
                context_chars=len(user_prompt),
            )
            raise UpstreamTimeoutError(f"AI provider timed out: {exc}") from exc
        except LLMBadResponseError as exc:
            self._record_invocation(
                kind="patch",
                finding=finding,
                provider_name=provider.name,
                model=response_model(provider),
                status="failed",
                error=str(exc),
                context_chars=len(user_prompt),
            )
            raise UpstreamError(f"AI provider returned an unusable response: {exc}") from exc
        except LLMError as exc:
            self._record_invocation(
                kind="patch",
                finding=finding,
                provider_name=provider.name,
                model=response_model(provider),
                status="failed",
                error=str(exc),
                context_chars=len(user_prompt),
            )
            raise UpstreamError(f"AI provider failed: {exc}") from exc

        proposal = self._validate_patch_output(response.text, finding)
        self._record_invocation(
            kind="patch",
            finding=finding,
            provider_name=provider.name,
            model=response_model(provider),
            status="succeeded",
            latency_ms=response.latency_ms,
            context_chars=len(user_prompt),
        )
        return proposal

    def _validate_patch_output(self, text: str, finding: Finding) -> PatchProposal:
        """Validate raw provider output into a PatchProposal (Pydantic-validated)."""
        text = text.strip()
        if not text:
            raise UpstreamError("AI provider returned an empty patch.")
        if len(text) > self.settings.ai_max_patch_chars:
            raise PayloadTooLargeError("AI provider patch exceeds the configured size limit.")
        if not text.startswith("---") and not text.startswith("diff --git"):
            # Some models wrap diffs in fences; strip a single fenced block.
            fenced = re.search(r"```(?:diff)?\n(.*?)```", text, re.DOTALL)
            if fenced:
                text = fenced.group(1).strip()
        if not text.startswith("---") and not text.startswith("diff --git"):
            raise UpstreamError("AI provider output is not a unified diff; patch request rejected.")
        file_paths = sorted(set(DIFF_HEADER_RE.findall(text)))
        try:
            return PatchProposal(unified_diff=text, file_paths=file_paths)
        except ValidationError as exc:
            raise UpstreamError("AI patch failed output validation.") from exc


def response_model(provider: LLMProvider) -> str:
    return getattr(provider, "model", "unknown")
