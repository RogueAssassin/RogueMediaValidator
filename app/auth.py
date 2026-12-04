"""Operator sign-in: signed session cookies and a small login throttle.

Sessions are stateless HMAC tokens. The signing key lives in the data volume so a sign-in
survives restarts and updates, and it is mixed with the admin password so changing the
password signs everyone out. No dependencies beyond the standard library.
"""

import base64
import hashlib
import hmac
import logging
import secrets
import time
from pathlib import Path

log = logging.getLogger("rmv.auth")

COOKIE_NAME = "rmv_session"
SHORT_SESSION_SECONDS = 12 * 3600
REMEMBER_SECONDS = 30 * 24 * 3600


def safe_next(value: str | None, default: str = "/settings") -> str:
    """Only same-site paths are valid redirect targets."""
    if not value or not value.startswith("/") or value.startswith(("//", "/\\")):
        return default
    if "\n" in value or "\r" in value:
        return default
    return value


class SessionSigner:
    def __init__(self, key_path: Path, password: str):
        raw = self._load_key(key_path)
        self._key = hmac.new(raw, password.encode(), hashlib.sha256).digest()

    @staticmethod
    def _load_key(path: Path) -> bytes:
        try:
            if path.is_file():
                data = path.read_bytes()
                if len(data) >= 32:
                    return data
            data = secrets.token_bytes(32)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(0o600)
            return data
        except OSError as exc:
            log.warning("Session key could not be stored (%s); sign-ins will not survive a restart.", exc)
            return secrets.token_bytes(32)

    def _sign(self, payload: bytes) -> str:
        return hmac.new(self._key, payload, hashlib.sha256).hexdigest()

    def issue(self, username: str, remember: bool, now: float | None = None) -> tuple[str, int]:
        """Return (token, lifetime in seconds)."""
        lifetime = REMEMBER_SECONDS if remember else SHORT_SESSION_SECONDS
        expires = int((now if now is not None else time.time()) + lifetime)
        body = f"{username}\n{expires}".encode()
        payload = base64.urlsafe_b64encode(body).decode().rstrip("=")
        return f"{payload}.{self._sign(payload.encode())}", lifetime

    def verify(self, token: str | None, now: float | None = None) -> str | None:
        if not token or "." not in token:
            return None
        payload, _, signature = token.rpartition(".")
        if not hmac.compare_digest(signature, self._sign(payload.encode())):
            return None
        try:
            padded = payload + "=" * (-len(payload) % 4)
            username, expires = base64.urlsafe_b64decode(padded).decode().split("\n")
            if int(expires) < (now if now is not None else time.time()):
                return None
        except (ValueError, UnicodeDecodeError):
            return None
        return username


class LoginThrottle:
    """Lock a client/username pair for a minute after repeated failures."""

    def __init__(self, limit: int = 5, window: float = 300.0, lockout: float = 60.0):
        self.limit = limit
        self.window = window
        self.lockout = lockout
        self._state: dict[str, tuple[int, float, float]] = {}

    def retry_after(self, key: str, now: float | None = None) -> int:
        now = now if now is not None else time.monotonic()
        _, _, locked_until = self._state.get(key, (0, 0.0, 0.0))
        return max(0, int(locked_until - now) + (1 if locked_until > now else 0))

    def failure(self, key: str, now: float | None = None) -> None:
        now = now if now is not None else time.monotonic()
        if len(self._state) > 2000:
            self._state = {k: v for k, v in self._state.items() if v[2] > now or now - v[1] < self.window}
        count, first, _ = self._state.get(key, (0, now, 0.0))
        if now - first > self.window:
            count, first = 0, now
        count += 1
        locked_until = now + self.lockout if count >= self.limit else 0.0
        self._state[key] = (0 if locked_until else count, first, locked_until)

    def success(self, key: str) -> None:
        self._state.pop(key, None)
