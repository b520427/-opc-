"""Authentication, user profile, overview stats, and personal shelf routes."""
from __future__ import annotations

import json
import sqlite3
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ..database import get_conn, get_setting, now_ms, record_audit
from ..schemas import ChangePasswordRequest, LoginRequest, ProfileUpdateRequest, RegisterRequest
from ..security import (
    check_login_lockout,
    get_client_ip,
    hash_password,
    issue_session_token,
    record_login_event,
    require_active_user,
    require_user,
    serialize_user,
    verify_dummy_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1", tags=["auth-and-profile"])


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request) -> dict[str, Any]:
    username = payload.username.strip().lower()
    now = now_ms()
    user_id = f"u-{uuid.uuid4().hex[:10]}"
    pw_hash = hash_password(payload.password)
    initial = payload.name.strip()[0]
    client_ip = get_client_ip(request)
    ua = request.headers.get("user-agent", "")

    with get_conn() as conn:
        if not bool(get_setting(conn, "registration_enabled", True)):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="平台当前已关闭新用户自助注册")
        exists = conn.execute("SELECT 1 FROM users WHERE lower(username) = ?", (username,)).fetchone()
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")
        org_row = conn.execute("SELECT id FROM organizations WHERE name = ?", (payload.school.strip(),)).fetchone()
        org_id = org_row["id"] if org_row else "org-info"
        try:
            conn.execute(
                """
                INSERT INTO users (
                    id, username, password_hash, name, initial, role, admin_role, org_id, school, bio,
                    avatar_color, avatar_url, student_verified, verified_badge, verified_label,
                    status, token_version, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'student', '', ?, ?, '', '#2d9bf8', '', 0, 'none', '', 'active', 1, ?, ?)
                """,
                (user_id, username, pw_hash, payload.name.strip(), initial, org_id, payload.school.strip(), now, now),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在") from None
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        token = issue_session_token(conn, row, client_ip=client_ip, user_agent=ua)
        record_login_event(conn, username, user_id, client_ip, ua, True, "register_auto_login")
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    return {"accessToken": token, "tokenType": "Bearer", "user": serialize_user(row, include_private=True)}


@router.post("/auth/login")
def login(payload: LoginRequest, request: Request) -> dict[str, Any]:
    username = payload.username.strip().lower()
    client_ip = get_client_ip(request)
    ua = request.headers.get("user-agent", "")
    error_status: int | None = None
    error_detail = ""
    with get_conn() as conn:
        locked, wait_sec = check_login_lockout(conn, username, client_ip)
        if locked:
            record_login_event(conn, username, "", client_ip, ua, False, f"locked_{wait_sec}s")
            error_status = status.HTTP_429_TOO_MANY_REQUESTS
            error_detail = f"连续登录失败次数过多，请 {wait_sec} 秒后重试或联系管理员解锁"
        else:
            row = conn.execute("SELECT * FROM users WHERE lower(username) = ?", (username,)).fetchone()
            if not row:
                verify_dummy_password(payload.password)
                record_login_event(conn, username, "", client_ip, ua, False, "unknown_user")
                error_status = status.HTTP_401_UNAUTHORIZED
                error_detail = "用户名或密码错误"
            elif not verify_password(payload.password, row["password_hash"]):
                record_login_event(conn, username, row["id"], client_ip, ua, False, "invalid_password")
                error_status = status.HTTP_401_UNAUTHORIZED
                error_detail = "用户名或密码错误"
            elif row["status"] == "banned":
                record_login_event(conn, username, row["id"], client_ip, ua, False, "account_banned")
                error_status = status.HTTP_403_FORBIDDEN
                error_detail = "账号已被封禁"
            else:
                token = issue_session_token(conn, row, client_ip=client_ip, user_agent=ua)
                record_login_event(conn, username, row["id"], client_ip, ua, True, "password_login")
                row = conn.execute("SELECT * FROM users WHERE id = ?", (row["id"],)).fetchone()
    if error_status is not None:
        raise HTTPException(status_code=error_status, detail=error_detail)
    return {"accessToken": token, "tokenType": "Bearer", "user": serialize_user(row, include_private=True)}


@router.post("/auth/logout")
def logout(request: Request, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET token_version = token_version + 1, updated_at = ? WHERE id = ?",
            (now, user["id"]),
        )
        conn.execute(
            "UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
            (now, user["id"]),
        )
        if user["role"] == "admin":
            record_audit(conn, user["id"], "auth.logout", "user", user["id"], {}, client_ip=get_client_ip(request))
    return {"ok": True}


@router.post("/auth/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    user: dict[str, Any] = Depends(require_user),
) -> dict[str, Any]:
    if not verify_password(payload.oldPassword, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="当前密码不正确")
    new_hash = hash_password(payload.newPassword)
    now = now_ms()
    client_ip = get_client_ip(request)
    ua = request.headers.get("user-agent", "")
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash = ?, token_version = token_version + 1, updated_at = ? WHERE id = ?",
            (new_hash, now, user["id"]),
        )
        conn.execute(
            "UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL",
            (now, user["id"]),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        new_token = issue_session_token(conn, row, client_ip=client_ip, user_agent=ua)
        if user["role"] == "admin":
            record_audit(conn, user["id"], "auth.change_password", "user", user["id"], {}, client_ip=client_ip)
    return {"ok": True, "accessToken": new_token, "tokenType": "Bearer"}


@router.get("/me")
def get_me(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return {"user": serialize_user(user, include_private=True)}


@router.patch("/me")
def update_me(payload: ProfileUpdateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    fields: list[str] = []
    values: list[Any] = []
    if payload.name is not None:
        clean = payload.name.strip()
        fields.extend(["name = ?", "initial = ?"])
        values.extend([clean, clean[0]])
    if payload.school is not None:
        fields.append("school = ?")
        values.append(payload.school.strip())
    if payload.bio is not None:
        fields.append("bio = ?")
        values.append(payload.bio.strip())
    if payload.avatarUrl is not None:
        fields.append("avatar_url = ?")
        values.append(payload.avatarUrl.strip())
    if fields:
        fields.append("updated_at = ?")
        values.append(now_ms())
        values.append(user["id"])
        with get_conn() as conn:
            conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", values)
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        return {"user": serialize_user(row, include_private=True)}
    return {"user": serialize_user(user, include_private=True)}


@router.get("/me/overview")
def me_overview(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    uid = user["id"]
    with get_conn() as conn:
        own_works = conn.execute("SELECT COUNT(*) FROM works WHERE author_id = ? AND status != 'offline'", (uid,)).fetchone()[0]
        own_articles = conn.execute("SELECT COUNT(*) FROM posts WHERE author_id = ? AND status = 'published'", (uid,)).fetchone()[0]
        work_likes_received = conn.execute(
            "SELECT COUNT(*) FROM work_likes wl JOIN works w ON w.id = wl.work_id WHERE w.author_id = ?", (uid,)
        ).fetchone()[0]
        post_likes_received = conn.execute(
            "SELECT COALESCE(SUM(likes_base), 0) FROM posts WHERE author_id = ? AND status = 'published'", (uid,)
        ).fetchone()[0] + conn.execute(
            "SELECT COUNT(*) FROM post_likes pl JOIN posts p ON p.id = pl.post_id WHERE p.author_id = ?", (uid,)
        ).fetchone()[0]
        liked_count = conn.execute("SELECT COUNT(*) FROM work_likes WHERE user_id = ?", (uid,)).fetchone()[0]
        saved_count = conn.execute("SELECT COUNT(*) FROM work_saves WHERE user_id = ?", (uid,)).fetchone()[0]
        recent_count = conn.execute("SELECT COUNT(*) FROM work_trials WHERE user_id = ?", (uid,)).fetchone()[0]
        candidates_count = conn.execute("SELECT COUNT(*) FROM mentor_candidates WHERE mentor_id = ?", (uid,)).fetchone()[0]
        threads_count = conn.execute(
            """
            SELECT COUNT(DISTINCT CASE WHEN sender_id = ? THEN receiver_id ELSE sender_id END)
            FROM messages WHERE sender_id = ? OR receiver_id = ?
            """,
            (uid, uid, uid),
        ).fetchone()[0]
        unread_messages = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE receiver_id = ? AND is_read = 0", (uid,)
        ).fetchone()[0]
        pending_cert = conn.execute(
            "SELECT kind, status, org_name, unit_name FROM certifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (uid,),
        ).fetchone()

    return {
        "user": serialize_user(user, include_private=True),
        "stats": {
            "works": own_works,
            "articles": own_articles,
            "receivedLikes": work_likes_received + post_likes_received,
        },
        "counts": {
            "candidates": candidates_count,
            "threads": threads_count,
            "unreadMessages": unread_messages,
            "liked": liked_count,
            "saved": saved_count,
            "recent": recent_count,
        },
        "latestCert": dict(pending_cert) if pending_cert else None,
    }


@router.get("/me/shelf/{kind}")
def me_shelf(kind: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    uid = user["id"]
    with get_conn() as conn:
        if kind == "works":
            rows = conn.execute(
                "SELECT * FROM works WHERE author_id = ? ORDER BY created_at DESC", (uid,)
            ).fetchall()
        elif kind == "articles":
            rows = conn.execute(
                "SELECT * FROM posts WHERE author_id = ? AND status != 'deleted' ORDER BY created_at DESC", (uid,)
            ).fetchall()
            return {"kind": kind, "items": [dict(r) for r in rows]}
        elif kind == "liked":
            rows = conn.execute(
                """
                SELECT w.* FROM work_likes wl
                JOIN works w ON w.id = wl.work_id
                WHERE wl.user_id = ? AND w.status = 'published'
                ORDER BY wl.created_at DESC
                """,
                (uid,),
            ).fetchall()
        elif kind == "saved":
            rows = conn.execute(
                """
                SELECT w.* FROM work_saves ws
                JOIN works w ON w.id = ws.work_id
                WHERE ws.user_id = ? AND w.status = 'published'
                ORDER BY ws.created_at DESC
                """,
                (uid,),
            ).fetchall()
        elif kind == "recent":
            rows = conn.execute(
                """
                SELECT w.*, wt.last_tried_at, wt.trial_count FROM work_trials wt
                JOIN works w ON w.id = wt.work_id
                WHERE wt.user_id = ? AND w.status = 'published'
                ORDER BY wt.last_tried_at DESC
                """,
                (uid,),
            ).fetchall()
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不支持的列表类型")

    items = []
    for r in rows:
        d = dict(r)
        d["tags"] = json.loads(d.pop("tags_json", "[]") or "[]")
        items.append(d)
    return {"kind": kind, "items": items}
