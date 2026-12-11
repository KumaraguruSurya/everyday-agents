"""An optional password for the AI features, so strangers with the link can't use up your free AI key."""

import hmac
import os


def app_password() -> str | None:
    """The password set in .env or Streamlit Secrets, or None if there isn't one."""
    return os.getenv("APP_PASSWORD") or None


def ai_unlocked(entered: str, expected: str | None) -> bool:
    """No password set means open. Otherwise compare safely (compare_digest takes the same time
    whether the guess is close or not, so it doesn't leak hints)."""
    if not expected:
        return True
    return hmac.compare_digest(entered.encode(), expected.encode())
