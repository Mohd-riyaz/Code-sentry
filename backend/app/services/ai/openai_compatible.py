"""OpenAI-compatible chat-completions provider adapter.

The API key remains server-side. Temporary HTTP 503 responses are retried
a limited number of times; other errors are reported to the caller.
"""

from __future__ import annotations

import time

import httpx

from app.core.config import Settings
from app.services.ai.base import (
    LLMBadResponseError,
    LLMError,
    LLMProvider,
    LLMResponse,
    LLMTimeoutError,
)


class OpenAICompatibleProvider(LLMProvider):
    name = "openai-compatible"

    def __init__(self, settings: Settings) -> None:
        if not settings.ai_base_url or not settings.ai_api_key:
            raise LLMError(
                "OpenAI-compatible provider selected but "
                "AI_BASE_URL / AI_API_KEY are not configured."
            )

        self.base_url = settings.ai_base_url.rstrip("/")
        self.api_key = settings.ai_api_key
        self.model = settings.ai_model
        self.timeout = settings.ai_timeout_seconds
        self.max_completion_chars = settings.ai_max_patch_chars

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> LLMResponse:
        """Send a completion request and validate the provider response."""
        started = time.monotonic()

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 2048,
        }

        try:
            for attempt in range(3):
                response = httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                    },
                    json=payload,
                    timeout=self.timeout,
                )

                if response.status_code != 503 or attempt == 2:
                    break

                # Retry temporary 503 responses twice with short backoff.
                time.sleep(1 if attempt == 0 else 2)

        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"LLM provider timed out after {self.timeout}s."
            ) from exc

        except httpx.HTTPError as exc:
            raise LLMError(
                f"LLM provider request failed: {exc}"
            ) from exc

        if response.status_code == 429:
            raise LLMError(
                "LLM provider rate limited the request."
            )

        if response.status_code >= 400:
            raise LLMError(
                f"LLM provider returned HTTP {response.status_code}."
            )

        try:
            body = response.json()
            text = body["choices"][0]["message"]["content"]

        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMBadResponseError(
                "LLM provider response could not be parsed."
            ) from exc

        if not isinstance(text, str) or not text.strip():
            raise LLMBadResponseError(
                "LLM provider returned an empty completion."
            )

        if len(text) > self.max_completion_chars:
            raise LLMBadResponseError(
                "LLM provider completion exceeded the size limit."
            )

        return LLMResponse(
            text=text,
            provider=self.name,
            model=self.model,
            latency_ms=int(
                (time.monotonic() - started) * 1000
            ),
        )