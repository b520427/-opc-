"""Forum posts, nested comments, direct messages, certifications, reports, and opinions."""
from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from ..database import escape_like, get_conn, now_ms, record_audit
from ..schemas import (
    CertCreateRequest,
    CommentCreateRequest,
    MessageCreateRequest,
    OpinionCreateRequest,
    PostCreateRequest,
    ReportCreateRequest,
)
from ..security import get_client_ip, get_optional_user, require_active_user, require_user

router = APIRouter(prefix="/api/v1", tags=["community-and-messages"])


def _user_brief(row: Any) -> dict[str, Any] | None:
    if not row:
        return None
    return {
        "id": row["id"],
        "name": row["name"],
        "initial": row["initial"],
        "role": row["role"],
        "school": row["school"],
        "avatarColor": row["avatar_color"],
        "avatarUrl": row["avatar_url"],
        "verifiedBadge": row["verified_badge"],
        "verifiedLabel": row["verified_label"],
    }


def _format_post(conn: Any, row: Any, viewer_id: str | None = None, viewer_role: str = "") -> dict[str, Any]:
    d = dict(row)
    author = conn.execute("SELECT * FROM users WHERE id = ?", (d["author_id"],)).fetchone()
    ref_work = None
    if d["ref_work_id"]:
        rw = conn.execute(
            "SELECT id, title, work_type, college, cover_key, cover_url, status, author_id FROM works WHERE id = ?",
            (d["ref_work_id"],),
        ).fetchone()
        if rw and (rw["status"] == "published" or viewer_role == "admin" or (viewer_id and rw["author_id"] == viewer_id)):
            ref_work = {
                "id": rw["id"],
                "title": rw["title"],
                "work_type": rw["work_type"],
                "college": rw["college"],
                "cover_key": rw["cover_key"],
                "cover_url": rw["cover_url"],
            }
    like_delta = conn.execute("SELECT COUNT(*) FROM post_likes WHERE post_id = ?", (d["id"],)).fetchone()[0]
    save_delta = conn.execute("SELECT COUNT(*) FROM post_saves WHERE post_id = ?", (d["id"],)).fetchone()[0]
    comment_count = conn.execute(
        "SELECT COUNT(*) FROM comments WHERE post_id = ? AND status = 'published'", (d["id"],)
    ).fetchone()[0]
    viewer_liked = False
    viewer_saved = False
    if viewer_id:
        viewer_liked = bool(conn.execute("SELECT 1 FROM post_likes WHERE post_id = ? AND user_id = ?", (d["id"], viewer_id)).fetchone())
        viewer_saved = bool(conn.execute("SELECT 1 FROM post_saves WHERE post_id = ? AND user_id = ?", (d["id"], viewer_id)).fetchone())

    return {
        "id": d["id"],
        "kind": d["kind"],
        "title": d["title"],
        "content": d["content"],
        "photos": json.loads(d["photos_json"] or "[]"),
        "refWorkId": d["ref_work_id"],
        "refWork": ref_work,
        "author": _user_brief(author),
        "status": d["status"],
        "isPinned": bool(d["is_pinned"]),
        "isHot": bool(d["is_hot"]),
        "likes": int(d["likes_base"]) + like_delta,
        "saves": int(d["saves_base"]) + save_delta,
        "commentCount": comment_count,
        "viewer": {"liked": viewer_liked, "saved": viewer_saved},
        "createdAt": d["created_at"],
        "updatedAt": d["updated_at"],
    }


@router.get("/posts")
def list_posts(
    kind: str = Query(default="", max_length=32),
    q: str = Query(default="", max_length=100),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    viewer_id = user["id"] if user else None
    viewer_role = user["role"] if user else ""
    clauses = ["status = 'published'"]
    params: list[Any] = []
    if kind.strip() and kind.strip() != "全部":
        clauses.append("kind = ?")
        params.append(kind.strip())
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(title LIKE ? ESCAPE '\\' OR content LIKE ? ESCAPE '\\')")
        params.extend([kw, kw])
    where_sql = " AND ".join(clauses)
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM posts WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM posts WHERE {where_sql} ORDER BY is_pinned DESC, created_at DESC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()
        items = [_format_post(conn, r, viewer_id, viewer_role) for r in rows]
    return {"total": total, "items": items}


@router.get("/posts/{post_id}")
def get_post(post_id: str, user: dict[str, Any] | None = Depends(get_optional_user)) -> dict[str, Any]:
    viewer_id = user["id"] if user else None
    viewer_role = user["role"] if user else ""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not row or (row["status"] != "published" and (not user or user["role"] != "admin")):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="帖子不存在")
        post = _format_post(conn, row, viewer_id, viewer_role)
        comment_rows = conn.execute(
            "SELECT * FROM comments WHERE post_id = ? AND status = 'published' ORDER BY created_at ASC",
            (post_id,),
        ).fetchall()
        users_cache: dict[str, dict[str, Any] | None] = {}

        def load_user(uid: str | None) -> dict[str, Any] | None:
            if not uid:
                return None
            if uid not in users_cache:
                u = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
                users_cache[uid] = _user_brief(u)
            return users_cache[uid]

        top_map: dict[str, dict[str, Any]] = {}
        top_list: list[dict[str, Any]] = []
        for cr in comment_rows:
            cid = cr["id"]
            c_like_delta = conn.execute("SELECT COUNT(*) FROM comment_likes WHERE comment_id = ?", (cid,)).fetchone()[0]
            c_viewer_liked = bool(
                viewer_id and conn.execute("SELECT 1 FROM comment_likes WHERE comment_id = ? AND user_id = ?", (cid, viewer_id)).fetchone()
            )
            item = {
                "id": cid,
                "postId": cr["post_id"],
                "parentId": cr["parent_id"],
                "author": load_user(cr["author_id"]),
                "replyTo": load_user(cr["reply_to_user_id"]),
                "content": cr["content"],
                "likes": int(cr["likes_base"]) + c_like_delta,
                "viewerLiked": c_viewer_liked,
                "createdAt": cr["created_at"],
                "replies": [],
            }
            if not cr["parent_id"]:
                top_map[cid] = item
                top_list.append(item)
            elif cr["parent_id"] in top_map:
                top_map[cr["parent_id"]]["replies"].append(item)
            else:
                top_list.append(item)
    post["comments"] = top_list
    return {"post": post}


@router.post("/posts", status_code=status.HTTP_201_CREATED)
def create_post(payload: PostCreateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    now = now_ms()
    post_id = f"p-{uuid.uuid4().hex[:10]}"
    with get_conn() as conn:
        ref_work_id = payload.refWorkId.strip()
        if ref_work_id:
            rw = conn.execute("SELECT status FROM works WHERE id = ?", (ref_work_id,)).fetchone()
            if not rw or (rw["status"] != "published" and user["role"] != "admin"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="关联作品不存在或尚未发布")
        conn.execute(
            """
            INSERT INTO posts (
                id, author_id, kind, title, content, ref_work_id, photos_json,
                status, is_pinned, is_hot, likes_base, saves_base, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'published', 0, 0, 0, 0, ?, ?)
            """,
            (
                post_id,
                user["id"],
                payload.kind,
                payload.title.strip(),
                payload.content.strip(),
                ref_work_id,
                json.dumps(payload.photos, ensure_ascii=False),
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
        post = _format_post(conn, row, user["id"], user["role"])
    return {"post": post}


@router.delete("/posts/{post_id}")
def delete_post(post_id: str, request: Request, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT author_id FROM posts WHERE id = ?", (post_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="帖子不存在")
        if row["author_id"] != user["id"] and user["role"] != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权删除此帖子")
        conn.execute("UPDATE posts SET status = 'deleted', updated_at = ? WHERE id = ?", (now_ms(), post_id))
        if user["role"] == "admin" and row["author_id"] != user["id"]:
            record_audit(conn, user["id"], "post.admin_delete", "post", post_id, {"authorId": row["author_id"]}, client_ip=get_client_ip(request))
    return {"ok": True}


@router.post("/posts/{post_id}/like")
def toggle_post_like(post_id: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT likes_base FROM posts WHERE id = ? AND status = 'published'", (post_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="帖子不存在")
        exists = conn.execute("SELECT 1 FROM post_likes WHERE post_id = ? AND user_id = ?", (post_id, user["id"])).fetchone()
        if exists:
            conn.execute("DELETE FROM post_likes WHERE post_id = ? AND user_id = ?", (post_id, user["id"]))
            liked_now = False
        else:
            conn.execute("INSERT INTO post_likes (post_id, user_id, created_at) VALUES (?, ?, ?)", (post_id, user["id"], now_ms()))
            liked_now = True
        delta = conn.execute("SELECT COUNT(*) FROM post_likes WHERE post_id = ?", (post_id,)).fetchone()[0]
    return {"liked": liked_now, "likes": int(row["likes_base"]) + delta}


@router.post("/posts/{post_id}/save")
def toggle_post_save(post_id: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT saves_base FROM posts WHERE id = ? AND status = 'published'", (post_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="帖子不存在")
        exists = conn.execute("SELECT 1 FROM post_saves WHERE post_id = ? AND user_id = ?", (post_id, user["id"])).fetchone()
        if exists:
            conn.execute("DELETE FROM post_saves WHERE post_id = ? AND user_id = ?", (post_id, user["id"]))
            saved_now = False
        else:
            conn.execute("INSERT INTO post_saves (post_id, user_id, created_at) VALUES (?, ?, ?)", (post_id, user["id"], now_ms()))
            saved_now = True
        delta = conn.execute("SELECT COUNT(*) FROM post_saves WHERE post_id = ?", (post_id,)).fetchone()[0]
    return {"saved": saved_now, "saves": int(row["saves_base"]) + delta}


@router.post("/posts/{post_id}/comments", status_code=status.HTTP_201_CREATED)
def create_comment(post_id: str, payload: CommentCreateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    now = now_ms()
    cid = f"c-{uuid.uuid4().hex[:10]}"
    parent_id = payload.parentId or None
    reply_to = payload.replyToUserId or None
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM posts WHERE id = ? AND status = 'published'", (post_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="帖子不存在")
        if parent_id:
            parent = conn.execute(
                "SELECT id, parent_id, author_id FROM comments WHERE id = ? AND post_id = ? AND status = 'published'",
                (parent_id, post_id),
            ).fetchone()
            if not parent:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="被回复的评论不存在")
            # Keep max 2-level nesting (Douyin/Weibo style)
            if parent["parent_id"]:
                parent_id = parent["parent_id"]
            if not reply_to:
                reply_to = parent["author_id"]
        if reply_to:
            if not conn.execute("SELECT 1 FROM users WHERE id = ?", (reply_to,)).fetchone():
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="回复目标用户不存在")
        conn.execute(
            """
            INSERT INTO comments (id, post_id, parent_id, reply_to_user_id, author_id, content, likes_base, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, 'published', ?)
            """,
            (cid, post_id, parent_id, reply_to, user["id"], payload.content.strip(), now),
        )
    return {"ok": True, "id": cid, "parentId": parent_id, "replyToUserId": reply_to, "createdAt": now}


@router.post("/comments/{comment_id}/like")
def toggle_comment_like(comment_id: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT likes_base FROM comments WHERE id = ? AND status = 'published'", (comment_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评论不存在")
        exists = conn.execute("SELECT 1 FROM comment_likes WHERE comment_id = ? AND user_id = ?", (comment_id, user["id"])).fetchone()
        if exists:
            conn.execute("DELETE FROM comment_likes WHERE comment_id = ? AND user_id = ?", (comment_id, user["id"]))
            liked_now = False
        else:
            conn.execute("INSERT INTO comment_likes (comment_id, user_id, created_at) VALUES (?, ?, ?)", (comment_id, user["id"], now_ms()))
            liked_now = True
        delta = conn.execute("SELECT COUNT(*) FROM comment_likes WHERE comment_id = ?", (comment_id,)).fetchone()[0]
    return {"liked": liked_now, "likes": int(row["likes_base"]) + delta}


# Direct messages
@router.get("/messages/threads")
def list_message_threads(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    uid = user["id"]
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT * FROM messages
            WHERE sender_id = ? OR receiver_id = ?
            ORDER BY created_at DESC
            """,
            (uid, uid),
        ).fetchall()
        seen: dict[str, dict[str, Any]] = {}
        for m in rows:
            peer_id = m["receiver_id"] if m["sender_id"] == uid else m["sender_id"]
            if peer_id not in seen:
                peer = conn.execute("SELECT * FROM users WHERE id = ?", (peer_id,)).fetchone()
                unread = conn.execute(
                    "SELECT COUNT(*) FROM messages WHERE sender_id = ? AND receiver_id = ? AND is_read = 0",
                    (peer_id, uid),
                ).fetchone()[0]
                seen[peer_id] = {
                    "peer": _user_brief(peer),
                    "lastMessage": {
                        "id": m["id"],
                        "kind": m["kind"],
                        "content": m["content"],
                        "mine": m["sender_id"] == uid,
                        "createdAt": m["created_at"],
                    },
                    "unread": unread,
                }
    return {"threads": list(seen.values())}


@router.get("/messages/threads/{peer_id}")
def get_thread_messages(peer_id: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    uid = user["id"]
    with get_conn() as conn:
        peer = conn.execute("SELECT * FROM users WHERE id = ?", (peer_id,)).fetchone()
        if not peer or (peer["status"] == "banned" and user["role"] != "admin"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="联系人不存在")
        conn.execute(
            "UPDATE messages SET is_read = 1 WHERE sender_id = ? AND receiver_id = ? AND is_read = 0",
            (peer_id, uid),
        )
        rows = conn.execute(
            """
            SELECT * FROM messages
            WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?)
            ORDER BY created_at ASC
            """,
            (uid, peer_id, peer_id, uid),
        ).fetchall()
        messages = [
            {
                "id": m["id"],
                "mine": m["sender_id"] == uid,
                "kind": m["kind"],
                "content": m["content"],
                "mediaUrl": m["media_url"],
                "refWorkId": m["ref_work_id"],
                "createdAt": m["created_at"],
            }
            for m in rows
        ]
    return {"peer": _user_brief(peer), "messages": messages}


@router.post("/messages/threads/{peer_id}", status_code=status.HTTP_201_CREATED)
def send_message(peer_id: str, payload: MessageCreateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    if peer_id == user["id"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能给自己发送私信")
    if payload.kind == "text" and not payload.content.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="私信内容不能为空")
    if payload.kind == "image" and not payload.mediaUrl.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="图片私信必须提供有效媒体地址")
    if payload.kind == "work" and not payload.refWorkId.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="作品卡片私信必须指定作品 ID")
    now = now_ms()
    mid = f"msg-{uuid.uuid4().hex[:10]}"
    with get_conn() as conn:
        peer = conn.execute("SELECT status FROM users WHERE id = ?", (peer_id,)).fetchone()
        if not peer or peer["status"] == "banned":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="联系人不存在")
        if payload.kind == "work":
            rw = conn.execute("SELECT 1 FROM works WHERE id = ? AND status = 'published'", (payload.refWorkId.strip(),)).fetchone()
            if not rw:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="所选作品不存在或未发布")
        conn.execute(
            """
            INSERT INTO messages (id, sender_id, receiver_id, kind, content, media_url, ref_work_id, is_read, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (mid, user["id"], peer_id, payload.kind, payload.content.strip(), payload.mediaUrl.strip(), payload.refWorkId.strip(), now),
        )
    return {
        "message": {
            "id": mid,
            "mine": True,
            "kind": payload.kind,
            "content": payload.content.strip(),
            "mediaUrl": payload.mediaUrl.strip(),
            "refWorkId": payload.refWorkId.strip(),
            "createdAt": now,
        }
    }


# Certifications (student verification without blue badge vs school/company blue badge)
@router.get("/certifications/me")
def my_certifications(user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM certifications WHERE user_id = ? ORDER BY created_at DESC",
            (user["id"],),
        ).fetchall()
    return {
        "studentVerified": bool(user["student_verified"]),
        "verifiedBadge": user["verified_badge"],
        "verifiedLabel": user["verified_label"],
        "applications": [dict(r) for r in rows],
    }


@router.post("/certifications", status_code=status.HTTP_201_CREATED)
def submit_certification(payload: CertCreateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    now = now_ms()
    cid = f"cert-{uuid.uuid4().hex[:10]}"
    with get_conn() as conn:
        if payload.kind == "student" and bool(user["student_verified"]):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="您已完成学生身份认证，无需重复申请")
        if payload.kind in ("school", "company") and user["verified_badge"] == payload.kind:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="您已拥有该级别的官方蓝标认证")
        existing = conn.execute(
            "SELECT 1 FROM certifications WHERE user_id = ? AND kind = ? AND status = 'pending'",
            (user["id"], payload.kind),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该类型认证申请正在审核中，请勿重复提交")
        conn.execute(
            """
            INSERT INTO certifications (id, user_id, kind, org_name, unit_name, remark, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (cid, user["id"], payload.kind, payload.orgName.strip(), payload.unitName.strip(), payload.remark.strip(), now),
        )
        row = conn.execute("SELECT * FROM certifications WHERE id = ?", (cid,)).fetchone()
    return {"application": dict(row)}


# Reports & platform opinions
@router.post("/reports", status_code=status.HTTP_201_CREATED)
def create_report(payload: ReportCreateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    rid = f"rep-{uuid.uuid4().hex[:10]}"
    now = now_ms()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO reports (id, reporter_id, target_type, target_id, reason, detail, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'open', ?)
            """,
            (rid, user["id"], payload.targetType, payload.targetId.strip(), payload.reason.strip(), payload.detail.strip(), now),
        )
    return {"ok": True, "id": rid}


@router.post("/opinions", status_code=status.HTTP_201_CREATED)
def create_opinion(payload: OpinionCreateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    oid = f"op-{uuid.uuid4().hex[:10]}"
    now = now_ms()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO opinions (id, user_id, category, content, contact, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'open', ?)
            """,
            (oid, user["id"], payload.category.strip(), payload.content.strip(), payload.contact.strip(), now),
        )
    return {"ok": True, "id": oid}
