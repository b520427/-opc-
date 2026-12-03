"""Enterprise security core: PBKDF2 hashing, strict HS256 JWT + jti sessions,
fine-grained RBAC, rate limiting, brute-force lockout, IP rules, API keys, and URL sanitization."""
from __future__ import annotations

import base64
from collections import defaultdict, deque
import hashlib
import hmac
import ipaddress
import json
import re
import secrets
import threading
import time
from typing import Any, Callable
from urllib.parse import urlparse

from fastapi import Depends, Header, HTTPException, Request, status

from . import config
from .database import get_conn, get_setting, now_ms

PBKDF2_ITERATIONS = 260_000
_DUMMY_HASH = "pbkdf2_sha256$260000$00112233445566778899aabbccddeeff$" + ("0" * 64)
_UPLOAD_PATH_RE = re.compile(r"^/uploads/[a-f0-9]{32}\.(png|jpg|webp|gif)$")


# ---------- Password Hashing ----------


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


def verify_dummy_password(password: str) -> None:
    """Constant-time mitigation when username does not exist."""
    verify_password(password, _DUMMY_HASH)


# ---------- URL & Export Sanitization ----------


def _is_forbidden_host(hostname: str) -> bool:
    host = hostname.strip().lower().rstrip(".")
    if not host or host in {"localhost", "ip6-localhost", "metadata.google.internal"} or host.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(host)
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        )
    except ValueError:
        return "." not in host


def validate_public_https_url(value: str, field_label: str = "链接") -> str:
    cleaned = value.strip()
    if any(ch.isspace() or ord(ch) < 32 for ch in cleaned):
        raise ValueError(f"{field_label}包含非法空白或控制字符")
    parsed = urlparse(cleaned)
    if parsed.scheme != "https" or not parsed.netloc or not parsed.hostname:
        raise ValueError(f"{field_label}必须使用合法的 HTTPS 地址")
    if parsed.username or parsed.password:
        raise ValueError(f"{field_label}不允许携带内嵌账号凭证")
    if _is_forbidden_host(parsed.hostname):
        raise ValueError(f"{field_label}不允许指向内网、本机或保留地址")
    return cleaned


def validate_safe_media_url(value: str, field_label: str = "媒体地址") -> str:
    cleaned = value.strip()
    if not cleaned:
        return ""
    if _UPLOAD_PATH_RE.match(cleaned):
        return cleaned
    return validate_public_https_url(cleaned, field_label=field_label)


def csv_safe_cell(value: Any) -> str:
    """Neutralize spreadsheet formula injection when exporting CSV files."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


# ---------- Strict HS256 JWT + Session Tracking ----------


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def create_access_token(
    user_id: str,
    role: str,
    token_version: int,
    jti: str | None = None,
    ttl_seconds: int | None = None,
) -> str:
    now = int(time.time())
    ttl = ttl_seconds or (config.ADMIN_TOKEN_TTL_SECONDS if role == "admin" else config.TOKEN_TTL_SECONDS)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id,
        "role": role,
        "tv": token_version,
        "jti": jti or secrets.token_hex(12),
        "iss": config.JWT_ISSUER,
        "aud": config.JWT_AUDIENCE,
        "iat": now,
        "exp": now + ttl,
    }
    head_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    body_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{head_b64}.{body_b64}".encode("ascii")
    sig = hmac.new(config.get_jwt_secret().encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{head_b64}.{body_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        head_b64, body_b64, sig_b64 = token.split(".", 2)
        header = json.loads(_b64url_decode(head_b64).decode("utf-8"))
        if header.get("alg") != "HS256" or header.get("typ") != "JWT":
            return None
        signing_input = f"{head_b64}.{body_b64}".encode("ascii")
        expected = hmac.new(config.get_jwt_secret().encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(_b64url_encode(expected), sig_b64):
            return None
        payload = json.loads(_b64url_decode(body_b64).decode("utf-8"))
        now = int(time.time())
        if int(payload.get("exp", 0)) < now:
            return None
        if payload.get("iss") != config.JWT_ISSUER:
            return None
        if payload.get("aud") != config.JWT_AUDIENCE:
            return None
        return payload
    except Exception:
        return None


def get_client_ip(request: Request | None) -> str:
    if not request:
        return "127.0.0.1"
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def issue_session_token(
    conn: Any,
    user_row: Any,
    client_ip: str = "",
    user_agent: str = "",
) -> str:
    jti = secrets.token_hex(12)
    ttl = config.ADMIN_TOKEN_TTL_SECONDS if user_row["role"] == "admin" else config.TOKEN_TTL_SECONDS
    now = now_ms()
    expires_at = now + ttl * 1000
    conn.execute(
        """
        INSERT INTO user_sessions (jti, user_id, client_ip, user_agent, created_at, last_seen_at, expires_at, revoked_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
        """,
        (jti, user_row["id"], client_ip[:64], user_agent[:240], now, now, expires_at),
    )
    conn.execute(
        "UPDATE users SET last_login_at = ?, last_login_ip = ? WHERE id = ?",
        (now, client_ip[:64], user_row["id"]),
    )
    return create_access_token(user_row["id"], user_row["role"], int(user_row["token_version"]), jti=jti, ttl_seconds=ttl)


# ---------- API Keys ----------


def generate_api_key() -> tuple[str, str, str]:
    raw_secret = f"ipk_live_{secrets.token_urlsafe(24)}"
    prefix = raw_secret[:16]
    key_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
    return raw_secret, prefix, key_hash


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


# ---------- Rate Limiter & Brute-Force Protection ----------


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(bucket[0] + window_seconds - now))
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def check_login_lockout(conn: Any, username: str, client_ip: str) -> tuple[bool, int]:
    max_failures = int(get_setting(conn, "login_max_failures", config.LOGIN_MAX_FAILURES) or config.LOGIN_MAX_FAILURES)
    lockout_sec = int(get_setting(conn, "login_lockout_seconds", config.LOGIN_LOCKOUT_SECONDS) or config.LOGIN_LOCKOUT_SECONDS)
    cutoff = now_ms() - lockout_sec * 1000
    rows = conn.execute(
        """
        SELECT success, created_at FROM login_events
        WHERE lower(username) = ? AND client_ip = ? AND created_at >= ?
        ORDER BY created_at DESC LIMIT ?
        """,
        (username.lower(), client_ip, cutoff, max_failures + 2),
    ).fetchall()
    consecutive_fails = 0
    latest_fail_at = 0
    for r in rows:
        if int(r["success"]) == 1:
            break
        consecutive_fails += 1
        if not latest_fail_at:
            latest_fail_at = int(r["created_at"])
    if consecutive_fails >= max_failures and latest_fail_at:
        remaining_ms = (latest_fail_at + lockout_sec * 1000) - now_ms()
        if remaining_ms > 0:
            return True, max(1, int(remaining_ms / 1000))
    return False, 0


def record_login_event(
    conn: Any,
    username: str,
    user_id: str,
    client_ip: str,
    user_agent: str,
    success: bool,
    reason: str = "",
) -> None:
    conn.execute(
        """
        INSERT INTO login_events (username, user_id, client_ip, user_agent, success, reason, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (username[:64], user_id[:64], client_ip[:64], user_agent[:240], 1 if success else 0, reason[:120], now_ms()),
    )


# ---------- IP Access Rules ----------


def ip_matches(client_ip: str, pattern: str) -> bool:
    pattern = pattern.strip()
    if not pattern:
        return False
    if pattern == client_ip:
        return True
    try:
        addr = ipaddress.ip_address(client_ip)
        if "/" in pattern:
            net = ipaddress.ip_network(pattern, strict=False)
            return addr in net
    except ValueError:
        pass
    return False


def is_ip_blocked(conn: Any, client_ip: str, is_admin_path: bool) -> str | None:
    now = now_ms()
    rows = conn.execute(
        """
        SELECT ip_pattern, rule_type, scope, reason FROM ip_rules
        WHERE is_active = 1 AND (expires_at IS NULL OR expires_at > ?)
        ORDER BY created_at DESC
        """,
        (now,),
    ).fetchall()
    for r in rows:
        if r["scope"] == "admin" and not is_admin_path:
            continue
        if r["rule_type"] == "allow" and ip_matches(client_ip, r["ip_pattern"]):
            return None
    for r in rows:
        if r["scope"] == "admin" and not is_admin_path:
            continue
        if r["rule_type"] == "deny" and ip_matches(client_ip, r["ip_pattern"]):
            return r["reason"] or "该 IP 已被安全策略限制访问"
    return None


# ---------- Serialization & Auth / RBAC Dependencies ----------


def serialize_user(row: Any, include_private: bool = False) -> dict[str, Any]:
    d = dict(row)
    out = {
        "id": d["id"],
        "username": d["username"],
        "name": d["name"],
        "initial": d["initial"],
        "role": d["role"],
        "adminRole": d.get("admin_role", "") or ("super_admin" if d["role"] == "admin" else ""),
        "orgId": d.get("org_id", ""),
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
        out["lastLoginAt"] = d.get("last_login_at")
        out["lastLoginIp"] = d.get("last_login_ip", "")
    return out


def get_user_permissions(conn: Any, user: dict[str, Any]) -> list[str]:
    if user["role"] != "admin":
        return []
    role_code = (user.get("admin_role") or "super_admin").strip()
    row = conn.execute("SELECT permissions_json FROM admin_roles WHERE code = ?", (role_code,)).fetchone()
    if not row:
        return list(config.ALL_PERMISSION_CODES) if role_code == "super_admin" else []
    try:
        perms = json.loads(row["permissions_json"] or "[]")
        return [p for p in perms if isinstance(p, str)]
    except Exception:
        return []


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
        jti = payload.get("jti")
        if jti:
            sess = conn.execute("SELECT revoked_at, expires_at FROM user_sessions WHERE jti = ?", (jti,)).fetchone()
            if sess:
                if sess["revoked_at"] is not None or int(sess["expires_at"]) < now_ms():
                    return None
                conn.execute("UPDATE user_sessions SET last_seen_at = ? WHERE jti = ?", (now_ms(), jti))
        user_dict = dict(row)
        user_dict["_jti"] = jti or ""
        return user_dict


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


def require_active_user(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    if user["status"] != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号当前处于禁言或受限状态，无法执行该操作")
    return user


def require_mentor(user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    if user["role"] not in ("mentor", "enterprise", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="仅认证高校导师、企业评审或管理员可使用备选清单")
    return user


def require_admin(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    if user["role"] != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理员权限")
    if user["status"] != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="管理员账号状态异常")
    return user


def require_permission(perm_code: str) -> Callable[..., dict[str, Any]]:
    """FastAPI dependency factory enforcing granular enterprise RBAC permission codes."""
    def _dependency(admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
        with get_conn() as conn:
            perms = get_user_permissions(conn, admin)
        if perm_code not in perms:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"当前管理员角色缺少权限：{perm_code}",
            )
        admin_copy = dict(admin)
        admin_copy["_permissions"] = perms
        return admin_copy

    _dependency._required_permission = perm_code  # type: ignore[attr-defined]
    return _dependency
