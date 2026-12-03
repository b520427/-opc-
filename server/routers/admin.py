"""Enterprise Admin Console APIs: BI Analytics, Content Operations, RBAC-guarded Moderation & Exports."""
from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from ..database import escape_like, get_conn, now_ms, record_audit
from ..schemas import (
    AdminCertBatchRequest,
    AdminCertReviewRequest,
    AdminCommentPatchRequest,
    AdminOpinionReplyRequest,
    AdminPostBatchRequest,
    AdminPostPatchRequest,
    AdminReportResolveRequest,
    AdminResetPasswordRequest,
    AdminUserBatchRequest,
    AdminUserPatchRequest,
    AdminWorkBatchRequest,
    AdminWorkPatchRequest,
    AnnouncementUpsertRequest,
)
from ..security import (
    csv_safe_cell,
    get_client_ip,
    get_user_permissions,
    hash_password,
    require_permission,
    serialize_user,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


def _csv_response(filename: str, headers: list[str], rows: list[list[Any]]) -> StreamingResponse:
    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow([csv_safe_cell(cell) for cell in row])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _date_buckets(days: int) -> list[str]:
    today = datetime.now(timezone.utc).date()
    return [(today - timedelta(days=offset)).isoformat() for offset in range(days - 1, -1, -1)]


def _ms_to_day(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).date().isoformat()


# ---------- Admin Session Context & Permissions ----------


@router.get("/me/permissions")
def admin_me_permissions(admin: dict[str, Any] = Depends(require_permission("dashboard:view"))) -> dict[str, Any]:
    with get_conn() as conn:
        perms = get_user_permissions(conn, admin)
        role_row = conn.execute(
            "SELECT code, name, description FROM admin_roles WHERE code = ?",
            (admin.get("admin_role") or "super_admin",),
        ).fetchone()
        badges = {
            "pendingWorks": conn.execute("SELECT COUNT(*) FROM works WHERE status = 'pending'").fetchone()[0],
            "pendingCerts": conn.execute("SELECT COUNT(*) FROM certifications WHERE status = 'pending'").fetchone()[0],
            "openReports": conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'open'").fetchone()[0],
            "openOpinions": conn.execute("SELECT COUNT(*) FROM opinions WHERE status = 'open'").fetchone()[0],
        }
    return {
        "admin": serialize_user(admin, include_private=True),
        "adminRole": dict(role_row) if role_row else {"code": "super_admin", "name": "超级管理员", "description": ""},
        "permissions": perms,
        "badges": badges,
    }


# ---------- 1. Overview Dashboard & BI Analytics ----------


@router.get("/dashboard")
def admin_dashboard(admin: dict[str, Any] = Depends(require_permission("dashboard:view"))) -> dict[str, Any]:
    now = now_ms()
    since_24h = now - 24 * 3600_000
    since_7d = now - 7 * 86400_000
    with get_conn() as conn:
        kpis = {
            "totalUsers": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "newUsers7d": conn.execute("SELECT COUNT(*) FROM users WHERE created_at >= ?", (since_7d,)).fetchone()[0],
            "totalWorks": conn.execute("SELECT COUNT(*) FROM works").fetchone()[0],
            "publishedWorks": conn.execute("SELECT COUNT(*) FROM works WHERE status = 'published'").fetchone()[0],
            "pendingWorks": conn.execute("SELECT COUNT(*) FROM works WHERE status = 'pending'").fetchone()[0],
            "totalPosts": conn.execute("SELECT COUNT(*) FROM posts WHERE status = 'published'").fetchone()[0],
            "totalComments": conn.execute("SELECT COUNT(*) FROM comments WHERE status = 'published'").fetchone()[0],
            "pendingCerts": conn.execute("SELECT COUNT(*) FROM certifications WHERE status = 'pending'").fetchone()[0],
            "openReports": conn.execute("SELECT COUNT(*) FROM reports WHERE status = 'open'").fetchone()[0],
            "openOpinions": conn.execute("SELECT COUNT(*) FROM opinions WHERE status = 'open'").fetchone()[0],
            "trials7d": conn.execute("SELECT COALESCE(SUM(heat_7d), 0) FROM works WHERE status = 'published'").fetchone()[0],
            "blueBadges": conn.execute("SELECT COUNT(*) FROM users WHERE verified_badge != 'none'").fetchone()[0],
            "activeOrgs": conn.execute("SELECT COUNT(*) FROM organizations WHERE status = 'active'").fetchone()[0],
            "activeSessions": conn.execute(
                "SELECT COUNT(*) FROM user_sessions WHERE revoked_at IS NULL AND expires_at > ?", (now,)
            ).fetchone()[0],
            "requests24h": conn.execute("SELECT COUNT(*) FROM request_metrics WHERE created_at >= ?", (since_24h,)).fetchone()[0],
            "errors24h": conn.execute(
                "SELECT COUNT(*) FROM request_metrics WHERE created_at >= ? AND status_code >= 500", (since_24h,)
            ).fetchone()[0],
            "avgLatency24h": round(
                float(
                    conn.execute(
                        "SELECT COALESCE(AVG(latency_ms), 0) FROM request_metrics WHERE created_at >= ?", (since_24h,)
                    ).fetchone()[0]
                ),
                1,
            ),
        }
        by_college = [
            dict(r)
            for r in conn.execute(
                "SELECT college, COUNT(*) AS count, COALESCE(SUM(heat_7d), 0) AS heat FROM works WHERE status = 'published' GROUP BY college ORDER BY count DESC"
            ).fetchall()
        ]
        by_type = [
            dict(r)
            for r in conn.execute(
                "SELECT work_type AS type, COUNT(*) AS count FROM works WHERE status = 'published' GROUP BY work_type ORDER BY count DESC"
            ).fetchall()
        ]
        days_list = _date_buckets(7)
        day_map = {d: {"date": d, "users": 0, "works": 0, "posts": 0, "requests": 0} for d in days_list}
        for tbl, key in (("users", "users"), ("works", "works"), ("posts", "posts"), ("request_metrics", "requests")):
            for r in conn.execute(f"SELECT created_at FROM {tbl} WHERE created_at >= ?", (since_7d,)).fetchall():
                dstr = _ms_to_day(int(r["created_at"]))
                if dstr in day_map:
                    day_map[dstr][key] += 1
        recent_audits = [
            {
                "id": a["id"],
                "actorName": a["actor_name"],
                "action": a["action"],
                "targetType": a["target_type"],
                "targetId": a["target_id"],
                "clientIp": a["client_ip"],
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
        recent_jobs = [
            dict(j)
            for j in conn.execute("SELECT job_key, name, last_status, last_run_at, last_summary FROM ops_jobs ORDER BY job_key").fetchall()
        ]
    return {
        "kpis": kpis,
        "byCollege": by_college,
        "byType": by_type,
        "trend7d": list(day_map.values()),
        "recentAudits": recent_audits,
        "opsJobs": recent_jobs,
        "admin": serialize_user(admin, include_private=True),
    }


@router.get("/analytics")
def admin_analytics(
    days: int = Query(default=14, ge=7, le=90),
    admin: dict[str, Any] = Depends(require_permission("analytics:view")),
) -> dict[str, Any]:
    now = now_ms()
    since_ms = now - days * 86400_000
    buckets = _date_buckets(days)
    series = {d: {"date": d, "users": 0, "works": 0, "posts": 0, "comments": 0, "requests": 0} for d in buckets}

    with get_conn() as conn:
        for tbl, key in (
            ("users", "users"),
            ("works", "works"),
            ("posts", "posts"),
            ("comments", "comments"),
            ("request_metrics", "requests"),
        ):
            for r in conn.execute(f"SELECT created_at FROM {tbl} WHERE created_at >= ?", (since_ms,)).fetchall():
                day = _ms_to_day(int(r["created_at"]))
                if day in series:
                    series[day][key] += 1

        funnel = [
            {"stage": "累计提交作品", "count": conn.execute("SELECT COUNT(*) FROM works").fetchone()[0]},
            {"stage": "审核通过发布", "count": conn.execute("SELECT COUNT(*) FROM works WHERE status = 'published'").fetchone()[0]},
            {"stage": "获得试用记录", "count": conn.execute("SELECT COUNT(*) FROM works WHERE status = 'published' AND heat_7d > 0").fetchone()[0]},
            {"stage": "获得点赞互动", "count": conn.execute("SELECT COUNT(DISTINCT work_id) FROM work_likes").fetchone()[0]},
            {"stage": "获得收藏沉淀", "count": conn.execute("SELECT COUNT(DISTINCT work_id) FROM work_saves").fetchone()[0]},
        ]
        by_delivery = [
            dict(r)
            for r in conn.execute(
                "SELECT delivery, COUNT(*) AS count, COALESCE(SUM(heat_7d), 0) AS heat7d FROM works WHERE status = 'published' GROUP BY delivery"
            ).fetchall()
        ]
        by_college = [
            dict(r)
            for r in conn.execute(
                """
                SELECT college,
                       COUNT(*) AS totalWorks,
                       SUM(CASE WHEN status = 'published' THEN 1 ELSE 0 END) AS publishedWorks,
                       COALESCE(SUM(heat_7d), 0) AS heat7d,
                       COALESCE(SUM(users_30d), 0) AS users30d,
                       ROUND(COALESCE(AVG(NULLIF(rating_avg, 0)), 0), 2) AS avgRating
                FROM works GROUP BY college ORDER BY heat7d DESC
                """
            ).fetchall()
        ]
        top_works = [
            dict(r)
            for r in conn.execute(
                """
                SELECT w.id, w.title, w.college, w.work_type, w.delivery, w.heat_7d, w.users_30d, w.rating_avg,
                       u.name AS author_name,
                       (SELECT COUNT(*) FROM work_likes wl WHERE wl.work_id = w.id) AS likes,
                       (SELECT COUNT(*) FROM work_saves ws WHERE ws.work_id = w.id) AS saves
                FROM works w LEFT JOIN users u ON u.id = w.author_id
                WHERE w.status = 'published'
                ORDER BY w.heat_7d DESC, w.users_30d DESC LIMIT 10
                """
            ).fetchall()
        ]
        top_authors = [
            dict(r)
            for r in conn.execute(
                """
                SELECT u.id, u.name, u.school, u.role, u.verified_badge,
                       COUNT(w.id) AS work_count,
                       COALESCE(SUM(w.heat_7d), 0) AS total_heat
                FROM users u
                JOIN works w ON w.author_id = u.id AND w.status = 'published'
                GROUP BY u.id ORDER BY total_heat DESC, work_count DESC LIMIT 8
                """
            ).fetchall()
        ]
        search_terms = [
            dict(r)
            for r in conn.execute(
                "SELECT keyword, COUNT(*) AS count FROM search_history GROUP BY keyword ORDER BY count DESC LIMIT 12"
            ).fetchall()
        ]
    return {
        "days": days,
        "series": list(series.values()),
        "funnel": funnel,
        "byDelivery": by_delivery,
        "byCollege": by_college,
        "topWorks": top_works,
        "topAuthors": top_authors,
        "searchTerms": search_terms,
    }


# ---------- 2. Works Review & Lifecycle ----------


@router.get("/works")
def admin_list_works(
    status_filter: str = Query(default="", alias="status", max_length=24),
    college: str = Query(default="", max_length=48),
    work_type: str = Query(default="", alias="workType", max_length=24),
    featured: str = Query(default="", max_length=8),
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("works:view")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("w.status = ?")
        params.append(status_filter.strip())
    if college.strip():
        clauses.append("w.college = ?")
        params.append(college.strip())
    if work_type.strip():
        clauses.append("w.work_type = ?")
        params.append(work_type.strip())
    if featured in ("true", "1"):
        clauses.append("w.featured = 1")
    elif featured in ("false", "0"):
        clauses.append("w.featured = 0")
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(w.title LIKE ? ESCAPE '\\' OR w.college LIKE ? ESCAPE '\\' OR u.name LIKE ? ESCAPE '\\' OR w.id LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw, kw])
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with get_conn() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM works w LEFT JOIN users u ON u.id = w.author_id WHERE {where_sql}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT w.*, u.name AS author_name, u.school AS author_school, u.verified_badge AS author_badge,
                   (SELECT COUNT(*) FROM work_likes wl WHERE wl.work_id = w.id) AS like_count,
                   (SELECT COUNT(*) FROM work_saves ws WHERE ws.work_id = w.id) AS save_count,
                   (SELECT COALESCE(SUM(wt.trial_count), 0) FROM work_trials wt WHERE wt.work_id = w.id) AS trial_count
            FROM works w LEFT JOIN users u ON u.id = w.author_id
            WHERE {where_sql}
            ORDER BY CASE w.status WHEN 'pending' THEN 0 WHEN 'published' THEN 1 ELSE 2 END, w.created_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["tags"] = json.loads(d.pop("tags_json", "[]") or "[]")
            d["featured"] = bool(d["featured"])
            d["nominated"] = bool(d["nominated"])
            d["export_allowed"] = bool(d["export_allowed"])
            items.append(d)
    return {"total": total, "page": page, "pageSize": page_size, "items": items}


@router.get("/works/export")
def admin_export_works(
    status_filter: str = Query(default="", alias="status", max_length=24),
    admin: dict[str, Any] = Depends(require_permission("works:view")),
) -> StreamingResponse:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("w.status = ?")
        params.append(status_filter.strip())
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT w.id, w.title, u.name AS author_name, w.college, w.work_type, w.delivery,
                   w.status, w.featured, w.nominated, w.heat_7d, w.users_30d, w.rating_avg, w.entry_url, w.created_at
            FROM works w LEFT JOIN users u ON u.id = w.author_id
            WHERE {' AND '.join(clauses)}
            ORDER BY w.created_at DESC LIMIT 2000
            """,
            params,
        ).fetchall()
    data = [
        [
            r["id"], r["title"], r["author_name"], r["college"], r["work_type"], r["delivery"],
            r["status"], "是" if r["featured"] else "否", "是" if r["nominated"] else "否",
            r["heat_7d"], r["users_30d"], r["rating_avg"], r["entry_url"], _ms_to_day(int(r["created_at"])),
        ]
        for r in rows
    ]
    return _csv_response(
        "works_export.csv",
        ["作品ID", "作品名称", "作者", "学院", "类型", "交付形态", "状态", "精选", "提名", "7日热度", "30日用户", "评分", "入口链接", "创建日期"],
        data,
    )


@router.get("/works/{work_id}")
def admin_get_work_detail(
    work_id: str,
    admin: dict[str, Any] = Depends(require_permission("works:view")),
) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT w.*, u.name AS author_name, u.username AS author_username, u.school AS author_school, u.verified_badge AS author_badge,
                   (SELECT COUNT(*) FROM work_likes wl WHERE wl.work_id = w.id) AS like_count,
                   (SELECT COUNT(*) FROM work_saves ws WHERE ws.work_id = w.id) AS save_count,
                   (SELECT COALESCE(SUM(wt.trial_count), 0) FROM work_trials wt WHERE wt.work_id = w.id) AS trial_count
            FROM works w LEFT JOIN users u ON u.id = w.author_id
            WHERE w.id = ?
            """,
            (work_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="作品不存在")
        d = dict(row)
        d["tags"] = json.loads(d.pop("tags_json", "[]") or "[]")
        d["featured"] = bool(d["featured"])
        d["nominated"] = bool(d["nominated"])
        versions = [
            dict(v)
            for v in conn.execute("SELECT * FROM work_versions WHERE work_id = ? ORDER BY created_at DESC LIMIT 20", (work_id,)).fetchall()
        ]
        reviews = [
            dict(r)
            for r in conn.execute(
                "SELECT wr.*, u.name AS user_name FROM work_reviews wr LEFT JOIN users u ON u.id = wr.user_id WHERE wr.work_id = ? ORDER BY wr.created_at DESC LIMIT 20",
                (work_id,),
            ).fetchall()
        ]
        feedbacks = [
            dict(f)
            for f in conn.execute(
                "SELECT wf.*, u.name AS user_name FROM work_feedbacks wf LEFT JOIN users u ON u.id = wf.user_id WHERE wf.work_id = ? ORDER BY wf.created_at DESC LIMIT 20",
                (work_id,),
            ).fetchall()
        ]
        reports = [
            dict(rep)
            for rep in conn.execute(
                "SELECT * FROM reports WHERE target_type = 'work' AND target_id = ? ORDER BY created_at DESC LIMIT 10",
                (work_id,),
            ).fetchall()
        ]
    return {"work": d, "versions": versions, "reviews": reviews, "feedbacks": feedbacks, "reports": reports}


@router.patch("/works/{work_id}")
def admin_patch_work(
    work_id: str,
    payload: AdminWorkPatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("works:review")),
) -> dict[str, Any]:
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
            changes["status"] = {"before": row["status"], "after": payload.status}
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
            record_audit(conn, admin["id"], "work.update", "work", work_id, changes, client_ip=get_client_ip(request))
        updated = conn.execute("SELECT * FROM works WHERE id = ?", (work_id,)).fetchone()
    return {"ok": True, "work": dict(updated)}


@router.post("/works/batch")
def admin_batch_works(
    payload: AdminWorkBatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("works:review")),
) -> dict[str, Any]:
    now = now_ms()
    affected = 0
    with get_conn() as conn:
        for wid in payload.ids:
            row = conn.execute("SELECT id FROM works WHERE id = ?", (wid,)).fetchone()
            if not row:
                continue
            if payload.action == "approve":
                conn.execute("UPDATE works SET status = 'published', review_note = ?, updated_at = ? WHERE id = ?", (payload.reviewNote or "批量审核通过", now, wid))
            elif payload.action == "reject":
                conn.execute("UPDATE works SET status = 'rejected', review_note = ?, updated_at = ? WHERE id = ?", (payload.reviewNote or "批量驳回", now, wid))
            elif payload.action == "offline":
                conn.execute("UPDATE works SET status = 'offline', review_note = ?, updated_at = ? WHERE id = ?", (payload.reviewNote or "批量下架", now, wid))
            elif payload.action == "feature":
                conn.execute("UPDATE works SET featured = 1, updated_at = ? WHERE id = ?", (now, wid))
            elif payload.action == "unfeature":
                conn.execute("UPDATE works SET featured = 0, updated_at = ? WHERE id = ?", (now, wid))
            affected += 1
        record_audit(
            conn,
            admin["id"],
            f"work.batch_{payload.action}",
            "work",
            f"batch({affected})",
            {"ids": payload.ids[:20], "count": affected, "note": payload.reviewNote},
            client_ip=get_client_ip(request),
        )
    return {"ok": True, "affected": affected}


# ---------- 3. Certifications (Student no-badge vs Official Blue Badge) ----------


@router.get("/certifications")
def admin_list_certifications(
    status_filter: str = Query(default="", alias="status", max_length=24),
    kind: str = Query(default="", max_length=24),
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("certs:review")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("c.status = ?")
        params.append(status_filter.strip())
    if kind.strip():
        clauses.append("c.kind = ?")
        params.append(kind.strip())
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(u.name LIKE ? ESCAPE '\\' OR u.username LIKE ? ESCAPE '\\' OR c.org_name LIKE ? ESCAPE '\\' OR c.unit_name LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw, kw])
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with get_conn() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM certifications c JOIN users u ON u.id = c.user_id WHERE {where_sql}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT c.*, u.name AS user_name, u.username, u.school AS user_school, u.role AS user_role, u.status AS user_status
            FROM certifications c JOIN users u ON u.id = c.user_id
            WHERE {where_sql}
            ORDER BY CASE c.status WHEN 'pending' THEN 0 ELSE 1 END, c.created_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "pageSize": page_size, "items": [dict(r) for r in rows]}


def _apply_cert_decision(conn: Any, cert: Any, decision: str, note: str, admin_id: str, client_ip: str) -> dict[str, Any]:
    if cert["status"] != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该认证申请已审核完毕，不可重复操作")
    target_user = conn.execute("SELECT id, status, role FROM users WHERE id = ?", (cert["user_id"],)).fetchone()
    if not target_user or (decision == "approved" and target_user["status"] == "banned"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="目标账号状态异常或已封禁，无法通过认证")
    now = now_ms()
    conn.execute(
        "UPDATE certifications SET status = ?, reviewer_id = ?, review_note = ?, reviewed_at = ? WHERE id = ?",
        (decision, admin_id, note, now, cert["id"]),
    )
    if decision == "approved":
        if cert["kind"] == "student":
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
        admin_id,
        f"certification.{decision}",
        "certification",
        cert["id"],
        {"userId": cert["user_id"], "kind": cert["kind"], "note": note},
        client_ip=client_ip,
    )
    return dict(conn.execute("SELECT * FROM certifications WHERE id = ?", (cert["id"],)).fetchone())


@router.post("/certifications/{cert_id}/review")
def admin_review_certification(
    cert_id: str,
    payload: AdminCertReviewRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("certs:review")),
) -> dict[str, Any]:
    with get_conn() as conn:
        cert = conn.execute("SELECT * FROM certifications WHERE id = ?", (cert_id,)).fetchone()
        if not cert:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="认证申请不存在")
        updated = _apply_cert_decision(conn, cert, payload.decision, payload.reviewNote.strip(), admin["id"], get_client_ip(request))
    return {"ok": True, "certification": updated}


@router.post("/certifications/batch")
def admin_batch_certifications(
    payload: AdminCertBatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("certs:review")),
) -> dict[str, Any]:
    processed = 0
    skipped = 0
    ip = get_client_ip(request)
    with get_conn() as conn:
        for cid in payload.ids:
            cert = conn.execute("SELECT * FROM certifications WHERE id = ?", (cid,)).fetchone()
            if not cert or cert["status"] != "pending":
                skipped += 1
                continue
            try:
                _apply_cert_decision(conn, cert, payload.decision, payload.reviewNote.strip() or "批量审核", admin["id"], ip)
                processed += 1
            except HTTPException:
                skipped += 1
    return {"ok": True, "processed": processed, "skipped": skipped}


# ---------- 4. Community Posts & Comments Moderation ----------


@router.get("/posts")
def admin_list_posts(
    status_filter: str = Query(default="", alias="status", max_length=24),
    kind: str = Query(default="", max_length=32),
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("community:moderate")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("p.status = ?")
        params.append(status_filter.strip())
    if kind.strip():
        clauses.append("p.kind = ?")
        params.append(kind.strip())
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(p.title LIKE ? ESCAPE '\\' OR p.content LIKE ? ESCAPE '\\' OR u.name LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw])
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with get_conn() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM posts p LEFT JOIN users u ON u.id = p.author_id WHERE {where_sql}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT p.*, u.name AS author_name, u.verified_badge AS author_badge,
                   (p.likes_base + (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = p.id)) AS like_count,
                   (p.saves_base + (SELECT COUNT(*) FROM post_saves ps WHERE ps.post_id = p.id)) AS save_count,
                   (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id AND c.status = 'published') AS comment_count
            FROM posts p LEFT JOIN users u ON u.id = p.author_id
            WHERE {where_sql}
            ORDER BY p.is_pinned DESC, p.created_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "pageSize": page_size, "items": [dict(r) for r in rows]}


@router.patch("/posts/{post_id}")
def admin_patch_post(
    post_id: str,
    payload: AdminPostPatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("community:moderate")),
) -> dict[str, Any]:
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
            record_audit(conn, admin["id"], "post.update", "post", post_id, {**changes, "note": payload.note}, client_ip=get_client_ip(request))
        updated = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    return {"ok": True, "post": dict(updated)}


@router.post("/posts/batch")
def admin_batch_posts(
    payload: AdminPostBatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("community:moderate")),
) -> dict[str, Any]:
    now = now_ms()
    affected = 0
    sql_map = {
        "publish": "UPDATE posts SET status = 'published', updated_at = ? WHERE id = ?",
        "hide": "UPDATE posts SET status = 'hidden', updated_at = ? WHERE id = ?",
        "pin": "UPDATE posts SET is_pinned = 1, updated_at = ? WHERE id = ?",
        "unpin": "UPDATE posts SET is_pinned = 0, updated_at = ? WHERE id = ?",
        "hot": "UPDATE posts SET is_hot = 1, updated_at = ? WHERE id = ?",
        "unhot": "UPDATE posts SET is_hot = 0, updated_at = ? WHERE id = ?",
    }
    with get_conn() as conn:
        for pid in payload.ids:
            cur = conn.execute(sql_map[payload.action], (now, pid))
            affected += cur.rowcount
        record_audit(
            conn,
            admin["id"],
            f"post.batch_{payload.action}",
            "post",
            f"batch({affected})",
            {"ids": payload.ids[:20], "note": payload.note},
            client_ip=get_client_ip(request),
        )
    return {"ok": True, "affected": affected}


@router.get("/comments")
def admin_list_comments(
    status_filter: str = Query(default="", alias="status", max_length=24),
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("community:moderate")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("c.status = ?")
        params.append(status_filter.strip())
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(c.content LIKE ? ESCAPE '\\' OR u.name LIKE ? ESCAPE '\\' OR p.title LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw])
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with get_conn() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM comments c LEFT JOIN users u ON u.id = c.author_id LEFT JOIN posts p ON p.id = c.post_id WHERE {where_sql}",
            params,
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT c.*, u.name AS author_name, p.title AS post_title,
                   (c.likes_base + (SELECT COUNT(*) FROM comment_likes cl WHERE cl.comment_id = c.id)) AS like_count
            FROM comments c
            LEFT JOIN users u ON u.id = c.author_id
            LEFT JOIN posts p ON p.id = c.post_id
            WHERE {where_sql}
            ORDER BY c.created_at DESC LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "pageSize": page_size, "items": [dict(r) for r in rows]}


@router.patch("/comments/{comment_id}")
def admin_patch_comment(
    comment_id: str,
    payload: AdminCommentPatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("community:moderate")),
) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM comments WHERE id = ?", (comment_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="评论不存在")
        conn.execute("UPDATE comments SET status = ? WHERE id = ?", (payload.status, comment_id))
        record_audit(
            conn,
            admin["id"],
            "comment.update",
            "comment",
            comment_id,
            {"status": payload.status, "note": payload.note},
            client_ip=get_client_ip(request),
        )
    return {"ok": True}


# ---------- 5. Users, Sessions & Access Control ----------


@router.get("/users")
def admin_list_users(
    role: str = Query(default="", max_length=24),
    status_filter: str = Query(default="", alias="status", max_length=24),
    org_id: str = Query(default="", alias="orgId", max_length=64),
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if role.strip():
        clauses.append("u.role = ?")
        params.append(role.strip())
    if status_filter.strip():
        clauses.append("u.status = ?")
        params.append(status_filter.strip())
    if org_id.strip():
        clauses.append("u.org_id = ?")
        params.append(org_id.strip())
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(u.name LIKE ? ESCAPE '\\' OR u.username LIKE ? ESCAPE '\\' OR u.school LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw])
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    now = now_ms()
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM users u WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT u.*, o.name AS org_name,
                   (SELECT COUNT(*) FROM works w WHERE w.author_id = u.id) AS work_count,
                   (SELECT COUNT(*) FROM user_sessions s WHERE s.user_id = u.id AND s.revoked_at IS NULL AND s.expires_at > ?) AS active_sessions
            FROM users u
            LEFT JOIN organizations o ON o.id = u.org_id
            WHERE {where_sql}
            ORDER BY CASE u.role WHEN 'admin' THEN 0 ELSE 1 END, u.created_at DESC
            LIMIT ? OFFSET ?
            """,
            [now, *params, page_size, offset],
        ).fetchall()
        items = []
        for r in rows:
            u_obj = serialize_user(r, include_private=True)
            u_obj["orgName"] = r["org_name"] or u_obj["school"]
            u_obj["workCount"] = r["work_count"]
            u_obj["activeSessions"] = r["active_sessions"]
            items.append(u_obj)
    return {"total": total, "page": page, "pageSize": page_size, "items": items}


@router.get("/users/export")
def admin_export_users(admin: dict[str, Any] = Depends(require_permission("users:manage"))) -> StreamingResponse:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT u.id, u.username, u.name, u.role, u.admin_role, u.school, u.student_verified,
                   u.verified_badge, u.verified_label, u.status, u.last_login_ip, u.created_at
            FROM users u ORDER BY u.created_at DESC LIMIT 5000
            """
        ).fetchall()
    data = [
        [
            r["id"], r["username"], r["name"], r["role"], r["admin_role"], r["school"],
            "已认证" if r["student_verified"] else "未认证", r["verified_badge"], r["verified_label"],
            r["status"], r["last_login_ip"], _ms_to_day(int(r["created_at"])),
        ]
        for r in rows
    ]
    return _csv_response(
        "users_export.csv",
        ["用户ID", "用户名", "昵称", "角色", "后台权限角色", "学院/机构", "学生认证", "蓝标类型", "蓝标文案", "状态", "最近登录IP", "注册日期"],
        data,
    )


@router.get("/users/{user_id}")
def admin_get_user_detail(
    user_id: str,
    admin: dict[str, Any] = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        works = [
            dict(w)
            for w in conn.execute(
                "SELECT id, title, work_type, status, heat_7d, created_at FROM works WHERE author_id = ? ORDER BY created_at DESC LIMIT 15",
                (user_id,),
            ).fetchall()
        ]
        posts = [
            dict(p)
            for p in conn.execute(
                "SELECT id, title, kind, status, created_at FROM posts WHERE author_id = ? ORDER BY created_at DESC LIMIT 15",
                (user_id,),
            ).fetchall()
        ]
        sessions = [
            dict(s)
            for s in conn.execute(
                "SELECT jti, client_ip, user_agent, created_at, last_seen_at, expires_at FROM user_sessions WHERE user_id = ? AND revoked_at IS NULL AND expires_at > ? ORDER BY last_seen_at DESC",
                (user_id, now),
            ).fetchall()
        ]
        logins = [
            dict(le)
            for le in conn.execute(
                "SELECT client_ip, user_agent, success, reason, created_at FROM login_events WHERE user_id = ? OR lower(username) = ? ORDER BY created_at DESC LIMIT 15",
                (user_id, row["username"].lower()),
            ).fetchall()
        ]
        certs = [
            dict(c)
            for c in conn.execute(
                "SELECT id, kind, org_name, unit_name, status, review_note, created_at FROM certifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 10",
                (user_id,),
            ).fetchall()
        ]
    return {
        "user": serialize_user(row, include_private=True),
        "works": works,
        "posts": posts,
        "sessions": sessions,
        "logins": logins,
        "certifications": certs,
    }


@router.patch("/users/{user_id}")
def admin_patch_user(
    user_id: str,
    payload: AdminUserPatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        if user_id == admin["id"]:
            if payload.status in ("banned", "muted"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能对自己执行禁言或封禁")
            if payload.role is not None and payload.role != "admin":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能撤销当前登录管理员的角色")
            if payload.adminRole is not None and payload.adminRole != (row["admin_role"] or "super_admin"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能降级当前登录账号的后台权限组")

        is_target_super = row["role"] == "admin" and (row["admin_role"] or "super_admin") == "super_admin"
        if is_target_super and (
            (payload.role is not None and payload.role != "admin")
            or (payload.adminRole is not None and payload.adminRole != "super_admin")
            or payload.status == "banned"
        ):
            super_cnt = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'admin' AND status = 'active' AND (admin_role = 'super_admin' OR admin_role = '')"
            ).fetchone()[0]
            if super_cnt <= 1:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="系统至少必须保留一名活跃超级管理员")

        updates: list[str] = []
        values: list[Any] = []
        changes: dict[str, Any] = {}
        must_revoke = False

        if payload.role is not None and payload.role != row["role"]:
            updates.append("role = ?")
            values.append(payload.role)
            changes["role"] = {"before": row["role"], "after": payload.role}
            must_revoke = True
            if payload.role == "admin" and not payload.adminRole and not row["admin_role"]:
                updates.append("admin_role = ?")
                values.append("content_auditor")
            elif payload.role != "admin":
                updates.append("admin_role = ?")
                values.append("")
        if payload.adminRole is not None:
            if payload.adminRole:
                if not conn.execute("SELECT 1 FROM admin_roles WHERE code = ?", (payload.adminRole,)).fetchone():
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="指定的后台权限角色不存在")
            updates.append("admin_role = ?")
            values.append(payload.adminRole)
            changes["adminRole"] = payload.adminRole
            must_revoke = True
        if payload.orgId is not None:
            if payload.orgId and not conn.execute("SELECT 1 FROM organizations WHERE id = ?", (payload.orgId,)).fetchone():
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="指定的组织不存在")
            updates.append("org_id = ?")
            values.append(payload.orgId)
            changes["orgId"] = payload.orgId
        if payload.status is not None and payload.status != row["status"]:
            updates.append("status = ?")
            values.append(payload.status)
            changes["status"] = {"before": row["status"], "after": payload.status}
            if payload.status in ("banned", "muted"):
                must_revoke = True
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

        if must_revoke:
            updates.append("token_version = token_version + 1")
            conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, user_id))
        if updates:
            updates.append("updated_at = ?")
            values.append(now)
            values.append(user_id)
            conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", values)
            record_audit(conn, admin["id"], "user.update", "user", user_id, changes, client_ip=get_client_ip(request))
        updated = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return {"ok": True, "user": serialize_user(updated, include_private=True)}


@router.post("/users/batch")
def admin_batch_users(
    payload: AdminUserBatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    now = now_ms()
    affected = 0
    skipped = 0
    with get_conn() as conn:
        for uid in payload.ids:
            if uid == admin["id"]:
                skipped += 1
                continue
            row = conn.execute("SELECT id, role, admin_role FROM users WHERE id = ?", (uid,)).fetchone()
            if not row:
                skipped += 1
                continue
            if row["role"] == "admin" and (row["admin_role"] or "super_admin") == "super_admin" and payload.action in ("mute", "ban"):
                skipped += 1
                continue
            if payload.action == "activate":
                conn.execute("UPDATE users SET status = 'active', updated_at = ? WHERE id = ?", (now, uid))
            elif payload.action == "mute":
                conn.execute("UPDATE users SET status = 'muted', token_version = token_version + 1, updated_at = ? WHERE id = ?", (now, uid))
                conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, uid))
            elif payload.action == "ban":
                conn.execute("UPDATE users SET status = 'banned', token_version = token_version + 1, updated_at = ? WHERE id = ?", (now, uid))
                conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, uid))
            elif payload.action == "revoke_sessions":
                conn.execute("UPDATE users SET token_version = token_version + 1, updated_at = ? WHERE id = ?", (now, uid))
                conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, uid))
            affected += 1
        record_audit(
            conn,
            admin["id"],
            f"user.batch_{payload.action}",
            "user",
            f"batch({affected})",
            {"ids": payload.ids[:20], "affected": affected, "skipped": skipped},
            client_ip=get_client_ip(request),
        )
    return {"ok": True, "affected": affected, "skipped": skipped}


@router.post("/users/{user_id}/revoke-sessions")
def admin_revoke_user_sessions(
    user_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        conn.execute("UPDATE users SET token_version = token_version + 1, updated_at = ? WHERE id = ?", (now, user_id))
        cur = conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, user_id))
        record_audit(conn, admin["id"], "user.revoke_sessions", "user", user_id, {"revokedCount": cur.rowcount}, client_ip=get_client_ip(request))
    return {"ok": True, "revokedCount": cur.rowcount}


@router.post("/users/{user_id}/reset-password")
def admin_reset_user_password(
    user_id: str,
    payload: AdminResetPasswordRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("users:manage")),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
        conn.execute(
            "UPDATE users SET password_hash = ?, token_version = token_version + 1, updated_at = ? WHERE id = ?",
            (hash_password(payload.newPassword), now, user_id),
        )
        conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE user_id = ? AND revoked_at IS NULL", (now, user_id))
        record_audit(conn, admin["id"], "user.reset_password", "user", user_id, {}, client_ip=get_client_ip(request))
    return {"ok": True}


# ---------- 6. Homepage Announcements ----------


@router.get("/announcements")
def admin_list_announcements(admin: dict[str, Any] = Depends(require_permission("announcements:manage"))) -> dict[str, Any]:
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
def admin_create_announcement(
    payload: AnnouncementUpsertRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("announcements:manage")),
) -> dict[str, Any]:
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
                aid, payload.title.strip(), payload.line1.strip(), payload.line2.strip(),
                json.dumps(payload.copyLines, ensure_ascii=False), payload.artKey.strip(), payload.coverUrl.strip(),
                payload.actionType.strip(), payload.actionLabel.strip(), payload.theme, payload.sortOrder,
                1 if payload.isActive else 0, now, now,
            ),
        )
        record_audit(conn, admin["id"], "announcement.create", "announcement", aid, {"title": payload.title.strip()}, client_ip=get_client_ip(request))
        row = conn.execute("SELECT * FROM announcements WHERE id = ?", (aid,)).fetchone()
    return {"ok": True, "announcement": dict(row)}


@router.patch("/announcements/{ann_id}")
def admin_update_announcement(
    ann_id: str,
    payload: AnnouncementUpsertRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("announcements:manage")),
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
                payload.title.strip(), payload.line1.strip(), payload.line2.strip(),
                json.dumps(payload.copyLines, ensure_ascii=False), payload.artKey.strip(), payload.coverUrl.strip(),
                payload.actionType.strip(), payload.actionLabel.strip(), payload.theme, payload.sortOrder,
                1 if payload.isActive else 0, now, ann_id,
            ),
        )
        record_audit(conn, admin["id"], "announcement.update", "announcement", ann_id, {"title": payload.title.strip()}, client_ip=get_client_ip(request))
        row = conn.execute("SELECT * FROM announcements WHERE id = ?", (ann_id,)).fetchone()
    return {"ok": True, "announcement": dict(row)}


@router.delete("/announcements/{ann_id}")
def admin_delete_announcement(
    ann_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("announcements:manage")),
) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM announcements WHERE id = ?", (ann_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="公告不存在")
        conn.execute("DELETE FROM announcements WHERE id = ?", (ann_id,))
        record_audit(conn, admin["id"], "announcement.delete", "announcement", ann_id, {}, client_ip=get_client_ip(request))
    return {"ok": True}


# ---------- 7. Governance: Reports & Opinions ----------


@router.get("/reports")
def admin_list_reports(
    status_filter: str = Query(default="", alias="status", max_length=24),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("governance:handle")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("r.status = ?")
        params.append(status_filter.strip())
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM reports r WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT r.*, u.name AS reporter_name
            FROM reports r LEFT JOIN users u ON u.id = r.reporter_id
            WHERE {where_sql}
            ORDER BY CASE r.status WHEN 'open' THEN 0 ELSE 1 END, r.created_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "pageSize": page_size, "items": [dict(r) for r in rows]}


@router.post("/reports/{report_id}/resolve")
def admin_resolve_report(
    report_id: str,
    payload: AdminReportResolveRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("governance:handle")),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        rep = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not rep:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="举报记录不存在")
        if rep["status"] != "open":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="该举报工单已办结")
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
                conn.execute(
                    "UPDATE users SET status = 'muted', token_version = token_version + 1, updated_at = ? WHERE id = ? AND status = 'active' AND role != 'admin'",
                    (now, rep["target_id"]),
                )
        record_audit(
            conn,
            admin["id"],
            f"report.{payload.status}",
            "report",
            report_id,
            {"targetType": rep["target_type"], "targetId": rep["target_id"], "takedown": payload.takedownTarget, "note": payload.handleNote.strip()},
            client_ip=get_client_ip(request),
        )
    return {"ok": True}


@router.get("/opinions")
def admin_list_opinions(
    status_filter: str = Query(default="", alias="status", max_length=24),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("governance:handle")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if status_filter.strip():
        clauses.append("o.status = ?")
        params.append(status_filter.strip())
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM opinions o WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT o.*, u.name AS user_name, u.school AS user_school
            FROM opinions o LEFT JOIN users u ON u.id = o.user_id
            WHERE {where_sql}
            ORDER BY CASE o.status WHEN 'open' THEN 0 ELSE 1 END, o.created_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "pageSize": page_size, "items": [dict(r) for r in rows]}


@router.patch("/opinions/{opinion_id}")
def admin_reply_opinion(
    opinion_id: str,
    payload: AdminOpinionReplyRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("governance:handle")),
) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM opinions WHERE id = ?", (opinion_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="意见记录不存在")
        conn.execute(
            "UPDATE opinions SET status = ?, reply_note = ? WHERE id = ?",
            (payload.status, payload.replyNote.strip(), opinion_id),
        )
        record_audit(
            conn, admin["id"], "opinion.update", "opinion", opinion_id,
            {"status": payload.status, "reply": payload.replyNote.strip()},
            client_ip=get_client_ip(request),
        )
    return {"ok": True}


# ---------- 8. Immutable Audit Logs ----------


@router.get("/audit-logs")
def admin_audit_logs(
    action: str = Query(default="", max_length=64),
    target_type: str = Query(default="", alias="targetType", max_length=32),
    q: str = Query(default="", max_length=100),
    limit: int = Query(default=30, ge=1, le=200),
    page: int = Query(default=1, ge=1),
    admin: dict[str, Any] = Depends(require_permission("audit:view")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if action.strip():
        clauses.append("al.action LIKE ? ESCAPE '\\'")
        params.append(f"%{escape_like(action.strip())}%")
    if target_type.strip():
        clauses.append("al.target_type = ?")
        params.append(target_type.strip())
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(u.name LIKE ? ESCAPE '\\' OR al.target_id LIKE ? ESCAPE '\\' OR al.detail_json LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw])
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * limit
    with get_conn() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) FROM audit_logs al LEFT JOIN users u ON u.id = al.actor_id WHERE {where_sql}", params
        ).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT al.*, u.name AS actor_name
            FROM audit_logs al LEFT JOIN users u ON u.id = al.actor_id
            WHERE {where_sql}
            ORDER BY al.created_at DESC LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()
        items = [
            {
                "id": r["id"],
                "actorId": r["actor_id"],
                "actorName": r["actor_name"],
                "action": r["action"],
                "targetType": r["target_type"],
                "targetId": r["target_id"],
                "clientIp": r["client_ip"],
                "detail": json.loads(r["detail_json"] or "{}"),
                "createdAt": r["created_at"],
            }
            for r in rows
        ]
    return {"total": total, "page": page, "pageSize": limit, "items": items}


@router.get("/audit-logs/export")
def admin_export_audit_logs(admin: dict[str, Any] = Depends(require_permission("audit:view"))) -> StreamingResponse:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT al.id, al.created_at, u.name AS actor_name, al.actor_id, al.client_ip,
                   al.action, al.target_type, al.target_id, al.detail_json
            FROM audit_logs al LEFT JOIN users u ON u.id = al.actor_id
            ORDER BY al.created_at DESC LIMIT 3000
            """
        ).fetchall()
    data = [
        [
            r["id"],
            datetime.fromtimestamp(int(r["created_at"]) / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
            r["actor_name"] or r["actor_id"],
            r["client_ip"],
            r["action"],
            r["target_type"],
            r["target_id"],
            r["detail_json"],
        ]
        for r in rows
    ]
    return _csv_response("audit_logs.csv", ["ID", "UTC时间", "操作人", "客户端IP", "动作", "目标类型", "目标ID", "明细JSON"], data)
