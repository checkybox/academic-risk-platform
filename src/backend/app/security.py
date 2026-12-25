"""Password hashing (Argon2id), opaque session tokens, and request hashing (ADR-005)."""

from __future__ import annotations

import hashlib
import json
import secrets
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

_password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,
    parallelism=1,
)


def hash_password(plain_password: str) -> str:
    """Hash a password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Verify a password against an Argon2id hash in constant time."""
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def generate_session_token() -> tuple[str, bytes]:
    """Generate a 256-bit URL-safe session token and its SHA-256 digest for DB storage."""
    raw_token = secrets.token_urlsafe(32)
    return raw_token, hash_session_token(raw_token)


def hash_session_token(raw_token: str) -> bytes:
    """Hash a presented cookie token with SHA-256 so raw tokens are never stored in DB."""
    return hashlib.sha256(raw_token.encode("utf-8")).digest()


def canonical_request_hash(payload: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 fingerprint for idempotency conflict detection."""
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode(
        "utf-8"
    )
    return hashlib.sha256(encoded).hexdigest()
