"""Deterministic mock LLM provider for tests and demos.

Failure modes are injectable via ``failure_mode`` (mirrored from settings) so
tests can exercise malformed responses, timeouts, provider errors, and
oversized outputs without network access.
"""

from __future__ import annotations

import time

from app.core.config import Settings
from app.services.ai.base import (
    LLMBadResponseError,
    LLMError,
    LLMProvider,
    LLMResponse,
    LLMTimeoutError,
)


class MockLLMProvider(LLMProvider):
    name = "mock"

    def __init__(self, settings: Settings) -> None:
        self.model = settings.ai_model
        self.max_patch_chars = settings.ai_max_patch_chars
        self.failure_mode = settings.ai_mock_failure_mode

    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        started = time.monotonic()
        if self.failure_mode == "timeout":
            raise LLMTimeoutError("Mock provider timed out (injected failure).")
        if self.failure_mode == "error":
            raise LLMError("Mock provider returned HTTP 500 (injected failure).")
        if self.failure_mode == "malformed":
            raise LLMBadResponseError("Mock provider returned malformed output (injected failure).")
        if self.failure_mode == "oversized":
            return LLMResponse(
                text="x" * (self.max_patch_chars + 1),
                provider=self.name,
                model=self.model,
                latency_ms=int((time.monotonic() - started) * 1000),
            )
        if "reviewing changes in a pull request" in system_prompt.lower():
            return LLMResponse(
                text='{"findings": []}',
                provider=self.name,
                model=self.model,
                latency_ms=int((time.monotonic() - started) * 1000),
            )
        is_patch = "unified diff" in system_prompt.lower()
        file_path, file_content = self._extract_file_context(user_prompt)

        if is_patch:
            text = self._build_applicable_diff(file_path, file_content)
        else:
            text = (
                "This finding was flagged by automated analysis. Based on the bounded context "
                "provided, the flagged line matches the rule's expected pattern. A fix would "
                "typically adjust the flagged construct to satisfy the rule. This explanation is "
                "AI-generated and must be verified against the actual code before acting on it."
            )
        return LLMResponse(
            text=text,
            provider=self.name,
            model=self.model,
            latency_ms=int((time.monotonic() - started) * 1000),
        )

    @staticmethod
    def _extract_file_context(user_prompt: str) -> tuple[str, str | None]:
        """Extract the (path, content) pair from the bounded context block."""
        lines = user_prompt.splitlines()
        try:
            start = lines.index("<untrusted_repository_content>")
        except ValueError:
            return "file.py", None
        path = "file.py"
        content_lines: list[str] = []
        in_content = False
        for line in lines[start + 1 :]:
            if line.startswith("--- ") and line.endswith(" ---"):
                path = line[4:-4].strip() or path
                in_content = True
                continue
            if line.strip() == "</untrusted_repository_content>":
                break
            if in_content:
                content_lines.append(line)
        content = "\n".join(content_lines)
        return path, (content if content.strip() else None)

    def _build_applicable_diff(self, file_path: str, content: str | None) -> str:
        """Deterministic diff that appends a fix comment to the end of the file.

        Built from the actual content provided in the prompt so the demo patch
        applies cleanly to the recorded revision.
        """
        if not content:
            return (
                f"--- a/{file_path}\n"
                f"+++ b/{file_path}\n"
                "@@ -1,1 +1,2 @@\n"
                "-# placeholder\n"
                "+# placeholder (mock provider had no file content)\n"
            )
        lines = content.split("\n")
        # Trim a single trailing empty element from a trailing newline.
        if lines and lines[-1] == "":
            lines = lines[:-1]
        count = len(lines)
        context_line = lines[-1] if lines else ""
        appended = "# addressed by CodeSentry AI (mock provider)"
        hunk_lines = [f" {context_line}", f"+{appended}"]
        return (
            f"--- a/{file_path}\n"
            f"+++ b/{file_path}\n"
            f"@@ -{count},1 +{count},2 @@\n" + "\n".join(hunk_lines) + "\n"
        )
