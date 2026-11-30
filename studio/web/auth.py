"""Optional passcode gate for LAN binding.

Loopback binding needs no passcode. When the server listens on a LAN address, a
passcode from `STUDIO_PASSCODE` protects every API and media request with an
HttpOnly cookie signed by a key generated at startup (HMAC-SHA256).

A client IP that fails the passcode 5 times in 5 minutes is refused for the rest of
that window, so a 6-digit passcode cannot be walked through by a machine on the same
network. A successful login clears the client's failures.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time

COOKIE_NAME = "studio_session"
_OPEN_PATHS = ("/api/login", "/api/health")

MAX_FAILURES = 5
FAILURE_WINDOW_S = 300.0


class Auth:
    def __init__(self, passcode: str | None) -> None:
        self.passcode = passcode
        self._key = secrets.token_bytes(32)
        self._failures: dict[str, list[float]] = {}

    @property
    def enabled(self) -> bool:
        return self.passcode is not None

    def check_passcode(self, candidate: str) -> bool:
        if self.passcode is None:
            return True
        return hmac.compare_digest(candidate.encode("utf-8"), self.passcode.encode("utf-8"))

    def blocked(self, client: str, now: float | None = None) -> bool:
        """True when this client has failed too often in the last five minutes."""
        recent = self._recent(client, now)
        return len(recent) >= MAX_FAILURES

    def record_failure(self, client: str, now: float | None = None) -> None:
        recent = self._recent(client, now)
        recent.append(time.time() if now is None else now)
        self._failures[client] = recent

    def reset(self, client: str) -> None:
        self._failures.pop(client, None)

    def _recent(self, client: str, now: float | None = None) -> list[float]:
        moment = time.time() if now is None else now
        kept = [stamp for stamp in self._failures.get(client, []) if moment - stamp < FAILURE_WINDOW_S]
        if kept:
            self._failures[client] = kept
        else:
            self._failures.pop(client, None)
        return kept

    def issue_token(self) -> str:
        nonce = secrets.token_urlsafe(24)
        return f"{nonce}.{self._sign(nonce)}"

    def valid_token(self, token: str | None) -> bool:
        if not self.enabled:
            return True
        if not token or "." not in token:
            return False
        nonce, signature = token.rsplit(".", 1)
        return hmac.compare_digest(signature, self._sign(nonce))

    def _sign(self, nonce: str) -> str:
        return hmac.new(self._key, nonce.encode("utf-8"), hashlib.sha256).hexdigest()

    @staticmethod
    def protected(path: str) -> bool:
        if path in _OPEN_PATHS:
            return False
        return path.startswith("/api/") or path.startswith("/media/")


__all__ = ["COOKIE_NAME", "FAILURE_WINDOW_S", "MAX_FAILURES", "Auth"]
