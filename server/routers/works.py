"""Homepage feed, works catalog, search, interactions, reviews, and mentor workspace routes."""
from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from .. import config
from ..database import escape_like, get_conn, get_setting, now_ms, record_audit
from ..schemas import (
    MentorCandidateRequest,
    WorkCreateRequest,
    WorkFeedbackRequest,
    WorkReviewRequest,
    WorkUpdateRequest,
)
from ..security import get_client_ip, get_optional_user, require_active_user, require_mentor, require_user

router = APIRouter(prefix="/api/v1", tags=["works-and-discovery"])


def _format_work(conn: Any, row: Any, viewer_id: str | None = None) -> dict[str, Any]:
    d = dict(row)
    author = conn.execute(
        "SELECT id, name, initial, role, school, avatar_color, avatar_url, verified_badge, verified_label FROM users WHERE id = ?",
        (d["author_id"],),
    ).fetchone()
    like_count = conn.execute("SELECT COUNT(*) FROM work_likes WHERE work_id = ?", (d["id"],)).fetchone()[0]
    save_count = conn.execute("SELECT COUNT(*) FROM work_saves WHERE work_id = ?", (d["id"],)).fetchone()[0]
    viewer_liked = False
    viewer_saved = False
    viewer_candidate = False
    if viewer_id:
        viewer_liked = bool(conn.execute("SELECT 1 FROM work_likes WHERE work_id = ? AND user_id = ?", (d["id"], viewer_id)).fetchone())
        viewer_saved = bool(conn.execute("SELECT 1 FROM work_saves WHERE work_id = ? AND user_id = ?", (d["id"], viewer_id)).fetchone())
        viewer_candidate = bool(conn.execute("SELECT 1 FROM mentor_candidates WHERE work_id = ? AND mentor_id = ?", (d["id"], viewer_id)).fetchone())

    return {
        "id": d["id"],
        "authorId": d["author_id"],
        "author": {
            "id": author["id"],
            "name": author["name"],
            "initial": author["initial"],
            "role": author["role"],
            "school": author["school"],
            "avatarColor": author["avatar_color"],
            "avatarUrl": author["avatar_url"],
            "verifiedBadge": author["verified_badge"],
            "verifiedLabel": author["verified_label"],
        } if author else None,
        "title": d["title"],
        "shortDesc": d["short_desc"],
        "description": d["description"],
        "college": d["college"],
        "workType": d["work_type"],
        "taskScene": d["task_scene"],
        "delivery": d["delivery"],
        "entryUrl": d["entry_url"],
        "coverKey": d["cover_key"],
        "coverUrl": d["cover_url"],
        "tags": json.loads(d["tags_json"] or "[]"),
        "version": d["version"],
        "changelog": d["changelog"],
        "sourceNote": d["source_note"],
        "licenseNote": d["license_note"],
        "limitsNote": d["limits_note"],
        "exportAllowed": bool(d["export_allowed"]),
        "status": d["status"],
        "featured": bool(d["featured"]),
        "nominated": bool(d["nominated"]),
        "metrics": {
            "heat7d": d["heat_7d"],
            "rise7d": d["rise_7d"],
            "reuse7d": d["reuse_7d"],
            "users30d": d["users_30d"],
            "repeat30d": d["repeat_30d"],
            "ratingAvg": round(float(d["rating_avg"]), 1),
            "ratingCount": d["rating_count"],
            "likes": like_count,
            "saves": save_count,
        },
        "viewer": {
            "liked": viewer_liked,
            "saved": viewer_saved,
            "inCandidates": viewer_candidate,
        },
        "createdAt": d["created_at"],
        "updatedAt": d["updated_at"],
    }


@router.get("/meta/options")
def meta_options() -> dict[str, Any]:
    return {
        "colleges": config.COLLEGES,
        "workTypes": config.WORK_TYPES,
        "postKinds": config.POST_KINDS,
    }


@router.get("/home/feed")
def home_feed(
    mode: str = Query(default="hot", pattern="^(hot|new|rank)$"),
    rank: str = Query(default="hot", pattern="^(hot|rise|new)$"),
    days: int = Query(default=7),
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    viewer_id = user["id"] if user else None
    with get_conn() as conn:
        ann_rows = conn.execute(
            "SELECT * FROM announcements WHERE is_active = 1 ORDER BY sort_order ASC, created_at DESC"
        ).fetchall()
        announcements = [
            {
                "id": a["id"],
                "title": a["title"],
                "line1": a["line1"],
                "line2": a["line2"],
                "copyLines": json.loads(a["copy_json"] or "[]"),
                "artKey": a["art_key"],
                "coverUrl": a["cover_url"],
                "actionType": a["action_type"],
                "actionLabel": a["action_label"],
                "theme": a["theme"],
                "sortOrder": a["sort_order"],
            }
            for a in ann_rows
        ]
        hot_posts = conn.execute(
            """
            SELECT id, title, kind, ref_work_id, likes_base, created_at
            FROM posts WHERE status = 'published'
            ORDER BY is_hot DESC, is_pinned DESC, likes_base DESC, created_at DESC
            LIMIT 6
            """
        ).fetchall()

        if mode == "new" or (mode == "rank" and rank == "new"):
            order_sql = "created_at DESC"
        elif mode == "rank" and rank == "rise":
            order_sql = "rise_7d DESC, heat_7d DESC"
        elif days == 30:
            order_sql = "users_30d DESC, repeat_30d DESC"
        else:
            order_sql = "featured DESC, heat_7d DESC, created_at DESC"

        work_rows = conn.execute(
            f"SELECT * FROM works WHERE status = 'published' ORDER BY {order_sql} LIMIT 30"
        ).fetchall()
        works = [_format_work(conn, row, viewer_id) for row in work_rows]

    return {
        "mode": mode,
        "rank": rank,
        "days": 30 if days == 30 else 7,
        "announcements": announcements,
        "hotDiscussions": [dict(p) for p in hot_posts],
        "works": works,
    }


@router.get("/works")
def list_works(
    q: str = Query(default="", max_length=100),
    college: str = Query(default="", max_length=48),
    workType: str = Query(default="", max_length=24),
    taskScene: str = Query(default="", max_length=48),
    sort: str = Query(default="hot", pattern="^(hot|rise|new)$"),
    days: int = Query(default=7),
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    viewer_id = user["id"] if user else None
    clauses = ["status = 'published'"]
    params: list[Any] = []
    if college.strip():
        clauses.append("college = ?")
        params.append(college.strip())
    if workType.strip():
        clauses.append("work_type = ?")
        params.append(workType.strip())
    if taskScene.strip():
        clauses.append("task_scene LIKE ? ESCAPE '\\'")
        params.append(f"%{escape_like(taskScene.strip())}%")
    keyword = q.strip()
    if keyword:
        like_kw = f"%{escape_like(keyword)}%"
        clauses.append(
            "(title LIKE ? ESCAPE '\\' OR short_desc LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\' "
            "OR tags_json LIKE ? ESCAPE '\\' OR college LIKE ? ESCAPE '\\')"
        )
        params.extend([like_kw, like_kw, like_kw, like_kw, like_kw])

    order_sql = {
        "new": "created_at DESC",
        "rise": "rise_7d DESC, heat_7d DESC",
        "hot": "users_30d DESC" if days == 30 else "heat_7d DESC, created_at DESC",
    }[sort]

    where_sql = " AND ".join(clauses)
    with get_conn() as conn:
        if keyword and viewer_id:
            conn.execute(
                "INSERT INTO search_history (user_id, keyword, created_at) VALUES (?, ?, ?)",
                (viewer_id, keyword[:40], now_ms()),
            )
            conn.execute(
                """
                DELETE FROM search_history
                WHERE user_id = ? AND id NOT IN (
                    SELECT id FROM search_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 30
                )
                """,
                (viewer_id, viewer_id),
            )
        total = conn.execute(f"SELECT COUNT(*) FROM works WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM works WHERE {where_sql} ORDER BY {order_sql} LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()
        items = [_format_work(conn, r, viewer_id) for r in rows]

    return {"total": total, "items": items}


@router.get("/search/hot")
def search_hot(user: dict[str, Any] | None = Depends(get_optional_user)) -> dict[str, Any]:
    history: list[str] = []
    with get_conn() as conn:
        configured = get_setting(conn, "hot_keywords", ["野外实习", "招新海报", "论文检索", "实验记录", "智能体", "排班助手"])
        hot_keywords = configured if isinstance(configured, list) and configured else ["野外实习", "招新海报", "论文检索", "实验记录", "智能体"]
        if user:
            rows = conn.execute(
                """
                SELECT keyword FROM search_history
                WHERE user_id = ?
                GROUP BY keyword
                ORDER BY MAX(created_at) DESC
                LIMIT 10
                """,
                (user["id"],),
            ).fetchall()
            history = [r["keyword"] for r in rows]
    return {"hot": hot_keywords, "history": history}


@router.get("/works/{work_id}")
def get_work(work_id: str, user: dict[str, Any] | None = Depends(get_optional_user)) -> dict[str, Any]:
    viewer_id = user["id"] if user else None
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
        if not row or (row["status"] != "published" and (not user or (user["id"] != row["author_id"] and user["role"] != "admin"))):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        work = _format_work(conn, row, viewer_id)
        versions = [
            dict(v)
            for v in conn.execute(
                "SELECT id, version, changelog, created_at FROM work_versions WHERE work_id = ? ORDER BY created_at DESC",
                (work_id,),
            ).fetchall()
        ]
        reviews = [
            {
                "id": r["id"],
                "userId": r["user_id"],
                "authorName": r["name"],
                "authorInitial": r["initial"],
                "authorColor": r["avatar_color"],
                "verifiedBadge": r["verified_badge"],
                "rating": r["rating"],
                "content": r["content"],
                "createdAt": r["created_at"],
            }
            for r in conn.execute(
                """
                SELECT wr.*, u.name, u.initial, u.avatar_color, u.verified_badge
                FROM work_reviews wr JOIN users u ON u.id = wr.user_id
                WHERE wr.work_id = ? ORDER BY wr.created_at DESC
                """,
                (work_id,),
            ).fetchall()
        ]
        feedbacks = [
            {
                "id": fb["id"],
                "userId": fb["user_id"],
                "authorName": fb["name"],
                "version": fb["version"],
                "summary": fb["summary"],
                "actualOutput": fb["actual_output"],
                "status": fb["status"],
                "createdAt": fb["created_at"],
            }
            for fb in conn.execute(
                """
                SELECT wf.*, u.name FROM work_feedbacks wf
                JOIN users u ON u.id = wf.user_id
                WHERE wf.work_id = ? ORDER BY wf.created_at DESC
                """,
                (work_id,),
            ).fetchall()
        ]
    work["versions"] = versions
    work["reviews"] = reviews
    work["feedbacks"] = feedbacks
    return {"work": work}


@router.post("/works", status_code=status.HTTP_201_CREATED)
def create_work(payload: WorkCreateRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    now = now_ms()
    work_id = f"w-{uuid.uuid4().hex[:10]}"
    with get_conn() as conn:
        student_cert_required = bool(get_setting(conn, "student_cert_required", True))
        if student_cert_required and user["role"] == "student" and not user["student_verified"]:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="请先完成校园身份认证后再发布作品")
        require_review = bool(get_setting(conn, "work_require_review", True))
        initial_status = "published" if (user["role"] == "admin" or not require_review) else "pending"
        conn.execute(
            """
            INSERT INTO works (
                id, author_id, title, short_desc, description, college, work_type,
                task_scene, delivery, entry_url, cover_key, cover_url, tags_json,
                version, changelog, source_note, license_note, limits_note,
                export_allowed, status, featured, nominated,
                heat_7d, rise_7d, reuse_7d, users_30d, repeat_30d,
                rating_avg, rating_count, review_note, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 1, 1, 0, 1, 0, 0, 0, '', ?, ?)
            """,
            (
                work_id,
                user["id"],
                payload.title.strip(),
                payload.shortDesc.strip(),
                payload.description.strip(),
                payload.college.strip(),
                payload.workType,
                payload.taskScene.strip(),
                payload.delivery,
                payload.entryUrl,
                payload.coverKey,
                payload.coverUrl.strip(),
                json.dumps([t.strip() for t in payload.tags if t.strip()], ensure_ascii=False),
                payload.version.strip(),
                payload.changelog.strip(),
                payload.sourceNote.strip(),
                payload.licenseNote.strip(),
                payload.limitsNote.strip(),
                1 if payload.exportAllowed else 0,
                initial_status,
                now,
                now,
            ),
        )
        conn.execute(
            "INSERT INTO work_versions (work_id, version, changelog, created_at) VALUES (?, ?, ?, ?)",
            (work_id, payload.version.strip(), payload.changelog.strip(), now),
        )
        row = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
        work = _format_work(conn, row, user["id"])
    return {"work": work}


@router.patch("/works/{work_id}")
def update_work(
    work_id: str,
    payload: WorkUpdateRequest,
    request: Request,
    user: dict[str, Any] = Depends(require_active_user),
) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        if row["author_id"] != user["id"] and user["role"] != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权编辑此作品")
        mapping = {
            "title": "title",
            "shortDesc": "short_desc",
            "description": "description",
            "college": "college",
            "workType": "work_type",
            "taskScene": "task_scene",
            "delivery": "delivery",
            "entryUrl": "entry_url",
            "coverUrl": "cover_url",
            "version": "version",
            "changelog": "changelog",
        }
        updates: list[str] = []
        values: list[Any] = []
        for field_name, col_name in mapping.items():
            val = getattr(payload, field_name)
            if val is not None:
                updates.append(f"{col_name} = ?")
                values.append(val.strip())
        if payload.tags is not None:
            updates.append("tags_json = ?")
            values.append(json.dumps([t.strip() for t in payload.tags if t.strip()], ensure_ascii=False))
        if payload.exportAllowed is not None:
            updates.append("export_allowed = ?")
            values.append(1 if payload.exportAllowed else 0)
        # Prevent moderation bypass when non-admin alters substantive fields on a published work
        substantive_changed = any(
            getattr(payload, f) is not None for f in ("title", "shortDesc", "description", "entryUrl", "coverUrl")
        )
        if (
            user["role"] != "admin"
            and row["status"] == "published"
            and substantive_changed
            and bool(get_setting(conn, "work_require_review", True))
        ):
            updates.append("status = ?")
            values.append("pending")
        now = now_ms()
        if updates:
            updates.append("updated_at = ?")
            values.append(now)
            values.append(work_id)
            conn.execute(f"UPDATE works SET {', '.join(updates)} WHERE id = ?", values)
            if payload.version and payload.version.strip() != row["version"]:
                conn.execute(
                    "INSERT INTO work_versions (work_id, version, changelog, created_at) VALUES (?, ?, ?, ?)",
                    (work_id, payload.version.strip(), (payload.changelog or "版本更新").strip(), now),
                )
            if user["role"] == "admin" and row["author_id"] != user["id"]:
                record_audit(conn, user["id"], "work.admin_edit", "work", work_id, {"fields": list(updates)}, client_ip=get_client_ip(request))
        updated = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
        work = _format_work(conn, updated, user["id"])
    return {"work": work}


@router.delete("/works/{work_id}")
def delete_work(work_id: str, request: Request, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT author_id FROM works WHERE id = ?", (work_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        if row["author_id"] != user["id"] and user["role"] != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="无权删除此作品")
        conn.execute("DELETE FROM works WHERE id = ?", (work_id,))
        if user["role"] == "admin" and row["author_id"] != user["id"]:
            record_audit(conn, user["id"], "work.admin_delete", "work", work_id, {"authorId": row["author_id"]}, client_ip=get_client_ip(request))
    return {"ok": True}


@router.post("/works/{work_id}/like")
def toggle_work_like(work_id: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM works WHERE id = ? AND status = 'published'", (work_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        exists = conn.execute("SELECT 1 FROM work_likes WHERE work_id = ? AND user_id = ?", (work_id, user["id"])).fetchone()
        if exists:
            conn.execute("DELETE FROM work_likes WHERE work_id = ? AND user_id = ?", (work_id, user["id"]))
            liked_now = False
        else:
            conn.execute("INSERT INTO work_likes (work_id, user_id, created_at) VALUES (?, ?, ?)", (work_id, user["id"], now_ms()))
            liked_now = True
        count = conn.execute("SELECT COUNT(*) FROM work_likes WHERE work_id = ?", (work_id,)).fetchone()[0]
    return {"liked": liked_now, "likes": count}


@router.post("/works/{work_id}/save")
def toggle_work_save(work_id: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM works WHERE id = ? AND status = 'published'", (work_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        exists = conn.execute("SELECT 1 FROM work_saves WHERE work_id = ? AND user_id = ?", (work_id, user["id"])).fetchone()
        if exists:
            conn.execute("DELETE FROM work_saves WHERE work_id = ? AND user_id = ?", (work_id, user["id"]))
            saved_now = False
        else:
            conn.execute("INSERT INTO work_saves (work_id, user_id, created_at) VALUES (?, ?, ?)", (work_id, user["id"], now_ms()))
            saved_now = True
        count = conn.execute("SELECT COUNT(*) FROM work_saves WHERE work_id = ?", (work_id,)).fetchone()[0]
    return {"saved": saved_now, "saves": count}


@router.post("/works/{work_id}/trial")
def record_work_trial(work_id: str, user: dict[str, Any] = Depends(require_user)) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM works WHERE id = ? AND status = 'published'", (work_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        existing = conn.execute(
            "SELECT id, trial_count, last_tried_at FROM work_trials WHERE work_id = ? AND user_id = ?",
            (work_id, user["id"]),
        ).fetchone()
        if existing:
            cooldown_passed = (now - int(existing["last_tried_at"])) >= 60_000
            conn.execute(
                "UPDATE work_trials SET trial_count = trial_count + ?, last_tried_at = ? WHERE id = ?",
                (1 if cooldown_passed else 0, now, existing["id"]),
            )
            if cooldown_passed:
                conn.execute("UPDATE works SET reuse_7d = reuse_7d + 1, repeat_30d = repeat_30d + 1 WHERE id = ?", (work_id,))
        else:
            conn.execute("INSERT INTO work_trials (work_id, user_id, trial_count, last_tried_at) VALUES (?, ?, 1, ?)", (work_id, user["id"], now))
            conn.execute("UPDATE works SET heat_7d = heat_7d + 1, users_30d = users_30d + 1 WHERE id = ?", (work_id,))
    return {"ok": True, "recordedAt": now}


@router.post("/works/{work_id}/reviews")
def submit_work_review(work_id: str, payload: WorkReviewRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM works WHERE id = ? AND status = 'published'", (work_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        conn.execute(
            """
            INSERT INTO work_reviews (work_id, user_id, rating, content, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(work_id, user_id) DO UPDATE SET rating = excluded.rating, content = excluded.content, created_at = excluded.created_at
            """,
            (work_id, user["id"], payload.rating, payload.content.strip(), now),
        )
        agg = conn.execute("SELECT AVG(rating) AS avg_r, COUNT(*) AS cnt FROM work_reviews WHERE work_id = ?", (work_id,)).fetchone()
        conn.execute(
            "UPDATE works SET rating_avg = ?, rating_count = ? WHERE id = ?",
            (round(float(agg["avg_r"] or 0), 2), int(agg["cnt"]), work_id),
        )
    return {"ok": True, "ratingAvg": round(float(agg["avg_r"] or 0), 1), "ratingCount": int(agg["cnt"])}


@router.post("/works/{work_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_work_feedback(work_id: str, payload: WorkFeedbackRequest, user: dict[str, Any] = Depends(require_active_user)) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        row = conn.execute("SELECT version FROM works WHERE id = ? AND status = 'published'", (work_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        cur = conn.execute(
            """
            INSERT INTO work_feedbacks (work_id, user_id, version, summary, actual_output, status, created_at)
            VALUES (?, ?, ?, ?, ?, 'open', ?)
            """,
            (work_id, user["id"], row["version"], payload.summary.strip(), payload.actualOutput.strip(), now),
        )
    return {"ok": True, "id": cur.lastrowid}


@router.get("/mentors/candidates")
def list_mentor_candidates(user: dict[str, Any] = Depends(require_mentor)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT mc.*, w.title, w.college, w.work_type, w.version, w.cover_key, w.cover_url, w.export_allowed
            FROM mentor_candidates mc
            JOIN works w ON w.id = mc.work_id
            WHERE mc.mentor_id = ? AND (w.status = 'published' OR ? = 'admin')
            ORDER BY mc.updated_at DESC
            """,
            (user["id"], user["role"]),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.put("/mentors/candidates/{work_id}")
def upsert_mentor_candidate(
    work_id: str,
    payload: MentorCandidateRequest,
    user: dict[str, Any] = Depends(require_mentor),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        work_row = conn.execute("SELECT status FROM works WHERE id = ?", (work_id,)).fetchone()
        if not work_row or (work_row["status"] != "published" and user["role"] != "admin"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        conn.execute(
            """
            INSERT INTO mentor_candidates (mentor_id, work_id, status, note, due_date, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(mentor_id, work_id) DO UPDATE SET
              status = excluded.status, note = excluded.note, due_date = excluded.due_date, updated_at = excluded.updated_at
            """,
            (user["id"], work_id, payload.status, payload.note.strip(), payload.dueDate.strip(), now),
        )
    return {"ok": True}


@router.delete("/mentors/candidates/{work_id}")
def remove_mentor_candidate(work_id: str, user: dict[str, Any] = Depends(require_mentor)) -> dict[str, Any]:
    with get_conn() as conn:
        conn.execute("DELETE FROM mentor_candidates WHERE mentor_id = ? AND work_id = ?", (user["id"], work_id))
    return {"ok": True}
