"""Provider-independent LLM interface."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    text: str
    provider: str
    model: str
    latency_ms: int | None = None


class LLMError(Exception):
    """Base error for LLM provider failures."""


class LLMTimeoutError(LLMError):
    pass


class LLMBadResponseError(LLMError):
    """Provider returned something unusable (malformed, empty, oversized)."""


class LLMProvider:
    """Interface for LLM providers.

    Implementations receive *bounded* context only and must treat all
    repository-derived content as untrusted data.
    """

    name: str = "provider"

    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:  # pragma: no cover
        raise NotImplementedError
