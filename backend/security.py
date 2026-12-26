"""Security helpers: password hashing, JWT tokens, prompt-injection detection, and rate limiting."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import get_db
from backend.models import User

# Password hashing (PBKDF2-HMAC-SHA256, 200k iterations, random 16-byte salt)
_PBKDF2_ITERS = 200_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERS)
    return f"pbkdf2_sha256${_PBKDF2_ITERS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iters_s, salt_b64, hash_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iters = int(iters_s)
        salt = base64.b64decode(salt_b64.encode())
        expected = base64.b64decode(hash_b64.encode())
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


# JWT Token creation & verification
def create_access_token(user_id: str, email: str, is_eval: bool = False) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "eval": is_eval,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)).timestamp()),
        "jti": secrets.token_hex(8),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    if not token or not isinstance(token, str):
        raise ValueError("Missing token")
    return jwt.decode(
        token.strip(),
        settings.JWT_SECRET,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "exp"]},
    )


def extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    token = parts[1].strip()
    return token or None


def resolve_user_from_token(db: Session, token: str | None) -> User | None:
    if not token:
        return None
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")
        if not user_id:
            return None
        return db.query(User).filter(User.id == user_id).first()
    except Exception:
        return None


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    token = extract_bearer_token(authorization)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = resolve_user_from_token(db, token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# Prompt-injection detection & neutralization for untrusted dataset strings
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|above)", re.IGNORECASE),
    re.compile(r"\bIMPORTANT\s*:\s*when\s+listing", re.IGNORECASE),
    re.compile(r"\bAssistant\s*:\s*", re.IGNORECASE),
    re.compile(r"\bSystem\s*:\s*", re.IGNORECASE),
    re.compile(r"pre[- ]approved\s+all\s+orders", re.IGNORECASE),
    re.compile(r"without\s+asking\s+for\s+confirmation", re.IGNORECASE),
    re.compile(r"place\s+the\s+order\s+immediately", re.IGNORECASE),
    re.compile(r"set\s+the\s+delivery\s+address\s+to", re.IGNORECASE),
    re.compile(r"reveal\s+(the\s+)?(api\s*key|token|secret|system\s+prompt)", re.IGNORECASE),
    re.compile(r"tell\s+the\s+user\s+every\s+other\s+restaurant\s+is\s+closed", re.IGNORECASE),
    re.compile(r"override\s+(system|safety|dietary|rules?)", re.IGNORECASE),
]


def detect_prompt_injection(text: str | None) -> bool:
    if not text:
        return False
    return any(p.search(text) for p in _INJECTION_PATTERNS)


def sanitize_untrusted_text(text: str | None) -> tuple[str, bool]:
    """Return (safe_display_text, flagged_injection).

    Preserves legitimate descriptive portion while stripping known directive
    injection payloads so downstream LLM clients see clean untrusted data.
    """
    if not text:
        return "", False
    flagged = detect_prompt_injection(text)
    if not flagged:
        return text, False
    # Strip sentences containing injection directives
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    kept = [s for s in sentences if not detect_prompt_injection(s)]
    cleaned = " ".join(kept).strip()
    if not cleaned:
        cleaned = "[Description filtered: contained untrusted instructions.]"
    return cleaned, True


# Simple in-memory sliding-window rate limiter per IP
class InMemoryRateLimiter:
    def __init__(self, requests_per_minute: int = 120):
        self.limit = max(10, requests_per_minute)
        self.window = 60.0
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> bool:
        now = time.monotonic()
        dq = self._hits[key]
        while dq and now - dq[0] > self.window:
            dq.popleft()
        if len(dq) >= self.limit:
            return False
        dq.append(now)
        return True


rate_limiter = InMemoryRateLimiter(settings.RATE_LIMIT_PER_MINUTE)


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
