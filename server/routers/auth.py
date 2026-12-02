"""Authentication, user profile, overview stats, and personal shelf routes."""
from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from ..database import get_conn, now_ms
from ..schemas import ChangePasswordRequest, LoginRequest, ProfileUpdateRequest, RegisterRequest
from ..security import (
    create_access_token,
    hash_password,
    require_user,
    serialize_user,
    verify_password,
)

router = APIRouter(prefix="/api/v1", tags=["auth-and-profile"])


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest) -> dict[str, Any]:
    username = payload.username.strip().lower()
    now = now_ms()
    user_id = f"u-{uuid.uuid4().hex[:10]}"
    pw_hash = hash_password(payload.password)
    initial = payload.name.strip()[0]

    with get_conn() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE lower(username) = ?", (username,)).fetchone()
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")
        conn.execute(
            """
            INSERT INTO users (
                id, username, password_hash, name, initial, role, school, bio,
                avatar_color, avatar_url, student_verified, verified_badge, verified_label,
                status, token_version, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, 'student', ?, '', '#2d9bf8', '', 0, 'none', '', 'active', 1, ?, ?)
            """,
            (user_id, username, pw_hash, payload.name.strip(), initial, payload.school.strip(), now, now),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    token = create_access_token(user_id, "student", 1)
    return {"accessToken": token, "tokenType": "Bearer", "user": serialize_user(row, include_private=True)}


@router.post("/auth/login")
def login(payload: LoginRequest) -> dict[str, Any]:
    username = payload.username.strip().lower()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE lower(username) = ?", (username,)).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    if row["status"] == "banned":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="账号已被封禁")
    token = create_access_token(row["id"], row["role"], int(row["token_version"]))
    return {"accessToken": token, "tokenType": "Bearer", "user": serialize_user(row, include_private=True)}


@router.post("/auth/logout")
def logout(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET token_version = token_version + 1, updated_at = ? WHERE id = ?",
            (now_ms(), user["id"]),
        )
    return {"ok": True}


@router.post("/auth/change-password")
def change_password(payload: ChangePasswordRequest, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    if not verify_password(payload.oldPassword, user["password_hash"]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="当前密码不正确")
    new_hash = hash_password(payload.newPassword)
    now = now_ms()
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash = ?, token_version = token_version + 1, updated_at = ? WHERE id = ?",
            (new_hash, now, user["id"]),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    new_token = create_access_token(row["id"], row["role"], int(row["token_version"]))
    return {"ok": True, "accessToken": new_token, "tokenType": "Bearer"}


@router.get("/me")
def get_me(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    return {"user": serialize_user(user, include_private=True)}


@router.patch("/me")
def update_me(payload: ProfileUpdateRequest, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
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
