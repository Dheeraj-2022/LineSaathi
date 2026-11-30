"""Password hashing (PBKDF2-SHA256, stdlib) and JWT session tokens."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
from datetime import timedelta

import jwt

from app.config import get_settings
from app.core.errors import Unauthorized
from app.core.util import now

_ITERATIONS = 200_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        _, iters, salt_b64, dk_b64 = encoded.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt_b64), int(iters))
        return hmac.compare_digest(dk, base64.b64decode(dk_b64))
    except Exception:
        return False


def create_token(user: dict) -> str:
    s = get_settings()
    payload = {
        "sub": user["id"],
        "org": user["org_id"],
        "role": user["role"],
        "iat": int(now().timestamp()),
        "exp": int((now() + timedelta(minutes=s.jwt_ttl_minutes)).timestamp()),
    }
    return jwt.encode(payload, s.jwt_secret, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError as e:
        raise Unauthorized("Session expired, please sign in again") from e
    except jwt.PyJWTError as e:
        raise Unauthorized("Invalid session token") from e
