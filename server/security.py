"""Password hashing, HS256 JWT tokens, and RBAC dependencies."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends, Header, HTTPException, status

from . import config
from .database import get_conn

PBKDF2_ITERATIONS = 120_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iter_str))
        return hmac.compare_digest(derived.hex(), expected_hex)
    except Exception:
        return False


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def create_access_token(user_id: str, role: str, token_version: int) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "role": role,
        "tv": token_version,
        "iat": now,
        "exp": now + config.TOKEN_TTL_SECONDS,
    }
    head_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    body_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{head_b64}.{body_b64}".encode("ascii")
    sig = hmac.new(config.get_jwt_secret().encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{head_b64}.{body_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        head_b64, body_b64, sig_b64 = token.split(".", 2)
        signing_input = f"{head_b64}.{body_b64}".encode("ascii")
        expected = hmac.new(config.get_jwt_secret().encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(_b64url_encode(expected), sig_b64):
            return None
        payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def serialize_user(row: Any, include_private: bool = False) -> dict[str, Any]:
    d = dict(row)
    out = {
        "id": d["id"],
        "username": d["username"],
        "name": d["name"],
        "initial": d["initial"],
        "role": d["role"],
        "school": d["school"],
        "bio": d["bio"],
        "avatarColor": d["avatar_color"],
        "avatarUrl": d["avatar_url"],
        "studentVerified": bool(d["student_verified"]),
        "verifiedBadge": d["verified_badge"],
        "verifiedLabel": d["verified_label"],
        "status": d["status"],
        "createdAt": d["created_at"],
    }
    if include_private:
        out["updatedAt"] = d["updated_at"]
    return out


def _load_user_from_header(authorization: str | None) -> dict[str, Any] | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization[7:].strip()
    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        return None
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (payload["sub"],)).fetchone()
        if not row:
            return None
        if int(row["token_version"]) != int(payload.get("tv", -1)):
            return None
        return dict(row)


def get_optional_user(authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
    user = _load_user_from_header(authorization)
    if user and user["status"] == "banned":
        return None
    return user


def require_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    user = _load_user_from_header(authorization)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录或登录已失效")
    if user["status"] == "banned":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被封禁，请联系平台运营")
    return user


def require_admin(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    if user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限")
    return user
