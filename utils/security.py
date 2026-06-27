from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime


def hash_password(password: str, salt: str | None = None) -> str:
    salt_bytes = secrets.token_bytes(16) if salt is None else base64.b64decode(salt.encode("utf-8"))
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_bytes,
        100_000,
    )
    return f"{base64.b64encode(salt_bytes).decode('utf-8')}${base64.b64encode(digest).decode('utf-8')}"


def verify_password(password: str, stored_value: str) -> bool:
    try:
        salt, digest = stored_value.split("$", maxsplit=1)
    except ValueError:
        return False

    expected = hash_password(password, salt=salt).split("$", maxsplit=1)[1]
    return hmac.compare_digest(expected, digest)


def utc_now_text() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat(sep=" ")
