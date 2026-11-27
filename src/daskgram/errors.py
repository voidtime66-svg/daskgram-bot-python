"""Errors raised by the library."""
from __future__ import annotations

from typing import Optional


class BotError(Exception):
    """The API answered with ``ok: false``.

    ``error_code`` mirrors Telegram's codes (400 bad request, 401 bad token,
    403 forbidden, 429 rate limited), so existing handlers keep working.
    """

    def __init__(
        self,
        method: str,
        error_code: int,
        description: str,
        retry_after: Optional[int] = None,
    ) -> None:
        self.method = method
        self.error_code = error_code
        self.description = description
        self.retry_after = retry_after
        super().__init__(f"{method}: [{error_code}] {description}")

    @property
    def is_rate_limit(self) -> bool:
        return self.error_code == 429


class NetworkError(Exception):
    """The request never reached the API (DNS, TLS, timeout, reset)."""
