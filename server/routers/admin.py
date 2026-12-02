"""Admin Management Console APIs with strict RBAC and immutable audit logging."""
from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ..database import get_conn, now_ms, record_audit
from ..schemas import (
    AdminCertReviewRequest,
    AdminOpinionReplyRequest,
    AdminPostPatchRequest,
    AdminReportResolveRequest,
    AdminUserPatchRequest,
    AdminWorkPatchRequest,
    AnnouncementUpsertRequest,
)
from ..security import require_admin, serialize_user

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.get("/dashboard")
def admin_dashboard(admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        kpis = {
            "totalUsers": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "totalWorks": conn.execute("SELECT COUNT(*) FROM works").fetchone()[0],
            "publishedWorks": conn.execute("SELECT COUNT(*) FROM works WHERE status = 'published'").fetchone()[0],
            "pendingWorks": conn.execute("SELECT COUNT(*) FROM works WHERE status = 'pending'").fetchone()[0],
            "totalPosts": conn.execute("SELECT COUNT(*) FROM posts WHERE status != 'deleted'").fetchone()[0],
            "pendingCerts": conn.execute("SELECT COUNT(*) FROM certifications WHERE status = 'pending'").fetchone()[0],
            "openReports": conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'open'").fetchone()[0],
            "openOpinions": conn.execute("SELECT COUNT(*) FROM opinions WHERE status = 'open'").fetchone()[0],
            "trials7d": conn.execute("SELECT COALESCE(SUM(heat_7d), 0) FROM works WHERE status = 'published'").fetchone()[0],
            "blueBadges": conn.execute("SELECT COUNT(*) FROM users WHERE verified_badge != 'none'").fetchone()[0],
        }
        by_college = [
            dict(r)
            for r in conn.execute(
                "SELECT college, COUNT(*) AS count FROM works WHERE status = 'published' GROUP BY college ORDER BY count DESC"
            ).fetchall()
        ]
        by_type = [
            dict(r)
            for r in conn.execute(
                "SELECT work_type AS type, COUNT(*) AS count FROM works WHERE status = 'published' GROUP BY work_type ORDER BY count DESC"
            ).fetchall()
        ]
        recent_audits = [
            {
                "id": a["id"],
                "actorName": a["actor_name"],
                "action": a["action"],
                "targetType": a["target_type"],
                "targetId": a["target_id"],
                "detail": json.loads(a["detail_json"] or "{}"),
                "createdAt": a["created_at"],
            }
            for a in conn.execute(
                """
                SELECT al.*, u.name AS actor_name FROM audit_logs al
                LEFT JOIN users u ON u.id = al.actor_id
                ORDER BY al.created_at DESC LIMIT 12
                """
            ).fetchall()
        ]
    return {"kpis": kpis, "byCollege": by_college, "byType": by_type, "recentAudits": recent_audits, "admin": serialize_user(admin)}


@router.get("/works")
def admin_list_works(
    status_filter: str = Query(default="", alias="status"),
    q: str = Query(default=""),
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("w.status = ?")
        params.append(status_filter.strip())
    if q.strip():
        kw = f"%{q.strip()}%"
        clauses.append("(w.title LIKE ? OR w.college LIKE ? OR u.name LIKE ?)")
        params.extend([kw, kw, kw])
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT w.*, u.name AS author_name, u.school AS author_school, u.verified_badge AS author_badge,
                   (SELECT COUNT(*) FROM work_likes wl WHERE wl.work_id = w.id) AS like_count,
                   (SELECT COUNT(*) FROM work_saves ws WHERE ws.work_id = w.id) AS save_count,
                   (SELECT COALESCE(SUM(wt.trial_count), 0) FROM work_trials wt WHERE wt.work_id = w.id) AS trial_count
            FROM works w LEFT JOIN users u ON u.id = w.author_id
            WHERE {' AND '.join(clauses)}
            ORDER BY CASE w.status WHEN 'pending' THEN 0 WHEN 'published' THEN 1 ELSE 2 END, w.created_at DESC
            """,
            params,
        ).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["tags"] = json.loads(d.pop("tags_json", "[]") or "[]")
            d["featured"] = bool(d["featured"])
            d["nominated"] = bool(d["nominated"])
            items.append(d)
    return {"items": items}


@router.patch("/works/{work_id}")
def admin_patch_work(work_id: str, payload: AdminWorkPatchRequest, admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        updates: list[str] = []
        values: list[Any] = []
        changes: dict[str, Any] = {}
        if payload.status is not None:
            updates.append("status = ?")
            values.append(payload.status)
            changes["status"] = payload.status
        if payload.featured is not None:
            updates.append("featured = ?")
            values.append(1 if payload.featured else 0)
            changes["featured"] = payload.featured
        if payload.nominated is not None:
            updates.append("nominated = ?")
            values.append(1 if payload.nominated else 0)
            changes["nominated"] = payload.nominated
        if payload.reviewNote:
            updates.append("review_note = ?")
            values.append(payload.reviewNote.strip())
            changes["reviewNote"] = payload.reviewNote.strip()
        if updates:
            updates.append("updated_at = ?")
            values.append(now_ms())
            values.append(work_id)
            conn.execute(f"UPDATE works SET {', '.join(updates)} WHERE id = ?", values)
            record_audit(conn, admin["id"], "work.update", "work", work_id, changes)
        updated = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
    return {"ok": True, "work": dict(updated)}


@router.get("/certifications")
def admin_list_certifications(
    status_filter: str = Query(default="", alias="status"),
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("c.status = ?")
        params.append(status_filter.strip())
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT c.*, u.name AS user_name, u.username, u.school AS user_school, u.role AS user_role
            FROM certifications c JOIN users u ON u.id = c.user_id
            WHERE {' AND '.join(clauses)}
            ORDER BY CASE c.status WHEN 'pending' THEN 0 ELSE 1 END, c.created_at DESC
            """,
            params,
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("/certifications/{cert_id}/review")
def admin_review_certification(
    cert_id: str,
    payload: AdminCertReviewRequest,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        cert = conn.execute("SELECT * FROM certifications WHERE id = ?", (cert_id,)).fetchone()
        if not cert:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="认证申请不存在")
        conn.execute(
            "UPDATE certifications SET status = ?, reviewer_id = ?, review_note = ?, reviewed_at = ? WHERE id = ?",
            (payload.decision, admin["id"], payload.reviewNote.strip(), now, cert_id),
        )
        if payload.decision == "approved":
            if cert["kind"] == "student":
                # Student certification unlocks publishing ONLY, no blue badge!
                conn.execute(
                    "UPDATE users SET student_verified = 1, school = ?, updated_at = ? WHERE id = ?",
                    (cert["unit_name"] or cert["org_name"], now, cert["user_id"]),
                )
            elif cert["kind"] in ("school", "company"):
                new_role = "mentor" if cert["kind"] == "school" else "enterprise"
                conn.execute(
                    """
                    UPDATE users
                    SET verified_badge = ?, verified_label = ?, role = CASE WHEN role = 'admin' THEN 'admin' ELSE ? END, updated_at = ?
                    WHERE id = ?
                    """,
                    (cert["kind"], cert["org_name"], new_role, now, cert["user_id"]),
                )
        record_audit(
            conn,
            admin["id"],
            f"certification.{payload.decision}",
            "certification",
            cert_id,
            {"userId": cert["user_id"], "kind": cert["kind"], "note": payload.reviewNote.strip()},
        )
        updated = conn.execute("SELECT * FROM certifications WHERE id = ?", (cert_id,)).fetchone()
    return {"ok": True, "certification": dict(updated)}


@router.get("/posts")
def admin_list_posts(
    status_filter: str = Query(default="", alias="status"),
    q: str = Query(default=""),
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("p.status = ?")
        params.append(status_filter.strip())
    if q.strip():
        kw = f"%{q.strip()}%"
        clauses.append("(p.title LIKE ? OR p.content LIKE ? OR u.name LIKE ?)")
        params.extend([kw, kw, kw])
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT p.*, u.name AS author_name, u.verified_badge AS author_badge,
                   (p.likes_base + (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = p.id)) AS like_count,
                   (p.saves_base + (SELECT COUNT(*) FROM post_saves ps WHERE ps.post_id = p.id)) AS save_count,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id AND c.status = 'published') AS comment_count
            FROM posts p LEFT JOIN users u ON u.id = p.author_id
            WHERE {' AND '.join(clauses)}
            ORDER BY p.is_pinned DESC, p.created_at DESC
            """,
            params,
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.patch("/posts/{post_id}")
def admin_patch_post(post_id: str, payload: AdminPostPatchRequest, admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM posts WHERE id = ?", (post_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="帖子不存在")
        updates: list[str] = []
        values: list[Any] = []
        changes: dict[str, Any] = {}
        if payload.status is not None:
            updates.append("status = ?")
            values.append(payload.status)
            changes["status"] = payload.status
        if payload.isPinned is not None:
            updates.append("is_pinned = ?")
            values.append(1 if payload.isPinned else 0)
            changes["isPinned"] = payload.isPinned
        if payload.isHot is not None:
            updates.append("is_hot = ?")
            values.append(1 if payload.isHot else 0)
            changes["isHot"] = payload.isHot
        if updates:
            updates.append("updated_at = ?")
            values.append(now_ms())
            values.append(post_id)
            conn.execute(f"UPDATE posts SET {', '.join(updates)} WHERE id = ?", values)
            record_audit(conn, admin["id"], "post.update", "post", post_id, {**changes, "note": payload.note})
        updated = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return {"ok": True, "post": dict(updated)}


@router.get("/users")
def admin_list_users(q: str = Query(default=""), admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if q.strip():
        kw = f"%{q.strip()}%"
        clauses.append("(name LIKE ? OR username LIKE ? OR school LIKE ?)")
        params.extend([kw, kw, kw])
    with get_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM users WHERE {' AND '.join(clauses)} ORDER BY created_at DESC",
            params,
        ).fetchall()
    return {"items": [serialize_user(r, include_private=True) for r in rows]}


@router.patch("/users/{user_id}")
def admin_patch_user(user_id: str, payload: AdminUserPatchRequest, admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        if user_id == admin["id"] and payload.status == "banned":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能封禁当前登录管理员")
        updates: list[str] = []
        values: list[Any] = []
        changes: dict[str, Any] = {}
        if payload.role is not None:
            updates.append("role = ?")
            values.append(payload.role)
            changes["role"] = payload.role
        if payload.status is not None:
            updates.append("status = ?")
            values.append(payload.status)
            changes["status"] = payload.status
            if payload.status == "banned":
                updates.append("token_version = token_version + 1")
        if payload.studentVerified is not None:
            updates.append("student_verified = ?")
            values.append(1 if payload.studentVerified else 0)
            changes["studentVerified"] = payload.studentVerified
        if payload.verifiedBadge is not None:
            updates.append("verified_badge = ?")
            values.append(payload.verifiedBadge)
            changes["verifiedBadge"] = payload.verifiedBadge
        if payload.verifiedLabel is not None:
            updates.append("verified_label = ?")
            values.append(payload.verifiedLabel.strip())
            changes["verifiedLabel"] = payload.verifiedLabel.strip()
        if updates:
            updates.append("updated_at = ?")
            values.append(now_ms())
            values.append(user_id)
            conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", values)
            record_audit(conn, admin["id"], "user.update", "user", user_id, changes)
        updated = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return {"ok": True, "user": serialize_user(updated, include_private=True)}


@router.get("/announcements")
def admin_list_announcements(admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM announcements ORDER BY sort_order ASC, created_at DESC").fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["copyLines"] = json.loads(d.pop("copy_json", "[]") or "[]")
            d["isActive"] = bool(d["is_active"])
            items.append(d)
    return {"items": items}


@router.post("/announcements", status_code=status.HTTP_201_CREATED)
def admin_create_announcement(payload: AnnouncementUpsertRequest, admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    now = now_ms()
    aid = f"ann-{uuid.uuid4().hex[:8]}"
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO announcements (
                id, title, line1, line2, copy_json, art_key, cover_url, action_type, action_label, theme, sort_order, is_active, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                aid,
                payload.title.strip(),
                payload.line1.strip(),
                payload.line2.strip(),
                json.dumps(payload.copyLines, ensure_ascii=False),
                payload.artKey.strip(),
                payload.coverUrl.strip(),
                payload.actionType.strip(),
                payload.actionLabel.strip(),
                payload.theme,
                payload.sortOrder,
                1 if payload.isActive else 0,
                now,
                now,
            ),
        )
        record_audit(conn, admin["id"], "announcement.create", "announcement", aid, {"title": payload.title.strip()})
        row = conn.execute("SELECT * FROM announcements WHERE id = ?", (aid,)).fetchone()
    return {"ok": True, "announcement": dict(row)}


@router.patch("/announcements/{ann_id}")
def admin_update_announcement(
    ann_id: str,
    payload: AnnouncementUpsertRequest,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM announcements WHERE id = ?", (ann_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="公告不存在")
        conn.execute(
            """
            UPDATE announcements
            SET title=?, line1=?, line2=?, copy_json=?, art_key=?, cover_url=?, action_type=?, action_label=?, theme=?, sort_order=?, is_active=?, updated_at=?
            WHERE id=?
            """,
            (
                payload.title.strip(),
                payload.line1.strip(),
                payload.line2.strip(),
                json.dumps(payload.copyLines, ensure_ascii=False),
                payload.artKey.strip(),
                payload.coverUrl.strip(),
                payload.actionType.strip(),
                payload.actionLabel.strip(),
                payload.theme,
                payload.sortOrder,
                1 if payload.isActive else 0,
                now,
                ann_id,
            ),
        )
        record_audit(conn, admin["id"], "announcement.update", "announcement", ann_id, {"title": payload.title.strip(), "isActive": payload.isActive})
        row = conn.execute("SELECT * FROM announcements WHERE id = ?", (ann_id,)).fetchone()
    return {"ok": True, "announcement": dict(row)}


@router.delete("/announcements/{ann_id}")
def admin_delete_announcement(ann_id: str, admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM announcements WHERE id = ?", (ann_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="公告不存在")
        conn.execute("DELETE FROM announcements WHERE id = ?", (ann_id,))
        record_audit(conn, admin["id"], "announcement.delete", "announcement", ann_id, {})
    return {"ok": True}


@router.get("/reports")
def admin_list_reports(admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT r.*, u.name AS reporter_name
            FROM reports r LEFT JOIN users u ON u.id = r.reporter_id
            ORDER BY CASE r.status WHEN 'open' THEN 0 ELSE 1 END, r.created_at DESC
            """
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("/reports/{report_id}/resolve")
def admin_resolve_report(
    report_id: str,
    payload: AdminReportResolveRequest,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        rep = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not rep:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="举报记录不存在")
        conn.execute(
            "UPDATE reports SET status = ?, handler_id = ?, handle_note = ?, handled_at = ? WHERE id = ?",
            (payload.status, admin["id"], payload.handleNote.strip(), now, report_id),
        )
        if payload.takedownTarget and payload.status == "resolved":
            if rep["target_type"] == "work":
                conn.execute("UPDATE works SET status = 'offline', updated_at = ? WHERE id = ?", (now, rep["target_id"]))
            elif rep["target_type"] == "post":
                conn.execute("UPDATE posts SET status = 'hidden', updated_at = ? WHERE id = ?", (now, rep["target_id"]))
            elif rep["target_type"] == "comment":
                conn.execute("UPDATE comments SET status = 'deleted' WHERE id = ?", (rep["target_id"],))
            elif rep["target_type"] == "user":
                conn.execute("UPDATE users SET status = 'muted', updated_at = ? WHERE id = ?", (now, rep["target_id"]))
        record_audit(
            conn,
            admin["id"],
            f"report.{payload.status}",
            "report",
            report_id,
            {"targetType": rep["target_type"], "targetId": rep["target_id"], "takedown": payload.takedownTarget, "note": payload.handleNote.strip()},
        )
    return {"ok": True}


@router.get("/opinions")
def admin_list_opinions(admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT o.*, u.name AS user_name, u.school AS user_school
            FROM opinions o LEFT JOIN users u ON u.id = o.user_id
            ORDER BY CASE o.status WHEN 'open' THEN 0 ELSE 1 END, o.created_at DESC
            """
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.patch("/opinions/{opinion_id}")
def admin_reply_opinion(
    opinion_id: str,
    payload: AdminOpinionReplyRequest,
    admin: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM opinions WHERE id = ?", (opinion_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="意见记录不存在")
        conn.execute(
            "UPDATE opinions SET status = ?, reply_note = ? WHERE id = ?",
            (payload.status, payload.replyNote.strip(), opinion_id),
        )
        record_audit(conn, admin["id"], "opinion.update", "opinion", opinion_id, {"status": payload.status, "reply": payload.replyNote.strip()})
    return {"ok": True}


@router.get("/audit-logs")
def admin_audit_logs(limit: int = Query(default=60, ge=1, le=200), admin: dict[str, Any] = Depends(require_admin)) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT al.*, u.name AS actor_name
            FROM audit_logs al LEFT JOIN users u ON u.id = al.actor_id
            ORDER BY al.created_at DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
        items = [
            {
                "id": r["id"],
                "actorId": r["actor_id"],
                "actorName": r["actor_name"],
                "action": r["action"],
                "targetType": r["target_type"],
                "targetId": r["target_id"],
                "detail": json.loads(r["detail_json"] or "{}"),
                "createdAt": r["created_at"],
            }
            for r in rows
        ]
    return {"items": items}
