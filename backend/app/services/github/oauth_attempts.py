"""Short-lived GitHub OAuth login attempts stored in Redis.

The browser-binding value is kept separate from the state sent to GitHub.
The callback must present both values. Successful consumption is single-use.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets

from redis import Redis

from app.services.github.oauth import AuthorizationRequest


ATTEMPT_TTL_SECONDS = 600
TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")

# Compare the browser-binding hash and delete the attempt atomically.
# A mismatched browser binding does not consume the attempt.
CONSUME_SCRIPT = """
local value = redis.call("GET", KEYS[1])

if not value then
    return nil
end

local attempt = cjson.decode(value)

if attempt.binding_hash ~= ARGV[1] then
    return nil
end

redis.call("DEL", KEYS[1])
return attempt.code_verifier
"""


class OAuthAttemptStore:
    """Store and consume temporary GitHub authorization attempts."""

    def __init__(self, redis_client: Redis) -> None:
        self.redis = redis_client

    @staticmethod
    def _key(state: str) -> str:
        return f"codesentry:oauth:attempt:{state}"

    def create(self, request: AuthorizationRequest) -> str:
        """Store an attempt and return its browser-binding value.

        The caller must place the returned value in an appropriately protected,
        short-lived browser cookie. That route is not implemented yet.
        """
        if not TOKEN_PATTERN.fullmatch(request.state):
            raise ValueError("Invalid authorization state.")

        browser_binding = secrets.token_urlsafe(32)
        binding_hash = hashlib.sha256(
            browser_binding.encode("ascii")
        ).hexdigest()

        payload = json.dumps(
            {
                "binding_hash": binding_hash,
                "code_verifier": request.code_verifier,
            },
            separators=(",", ":"),
        )

        stored = self.redis.set(
            self._key(request.state),
            payload,
            ex=ATTEMPT_TTL_SECONDS,
            nx=True,
        )

        if not stored:
            raise RuntimeError("Could not create OAuth login attempt.")

        return browser_binding

    def consume(self, state: str, browser_binding: str) -> str | None:
        """Return the PKCE verifier once for a valid browser and state.

        Return None for missing, expired, mismatched, or already-used attempts.
        Redis errors propagate to the caller.
        """
        if not TOKEN_PATTERN.fullmatch(state):
            return None

        if not TOKEN_PATTERN.fullmatch(browser_binding):
            return None

        binding_hash = hashlib.sha256(
            browser_binding.encode("ascii")
        ).hexdigest()

        result = self.redis.eval(
            CONSUME_SCRIPT,
            1,
            self._key(state),
            binding_hash,
        )

        if result is None:
            return None

        if isinstance(result, bytes):
            return result.decode("utf-8")

        return str(result)