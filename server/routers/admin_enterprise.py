"""Enterprise SaaS Modules: Multi-Org Tenants, Fine-Grained RBAC, System Settings,
SRE Telemetry, Online DB Backup/Maintenance, Scheduled Ops Jobs & Security Center."""
from __future__ import annotations

import ipaddress
import json
import os
import platform
import re
import shutil
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse

from .. import config
from ..database import escape_like, get_conn, get_db_path, now_ms, record_audit
from ..schemas import (
    AdminRoleUpsertRequest,
    ApiKeyCreateRequest,
    IpRuleCreateRequest,
    OrgUpsertRequest,
    SystemSettingsPatchRequest,
    UnlockLoginRequest,
)
from ..security import generate_api_key, get_client_ip, ip_matches, require_permission
from ..security_audit import run_full_security_audit

router = APIRouter(prefix="/api/v1/admin", tags=["admin-enterprise"])
_PROCESS_START_TS = time.time()
_BACKUP_NAME_RE = re.compile(r"^planet-\d{8}-\d{6}(?:-[a-f0-9]{4})?\.db$")


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(float(ordered[idx]), 2)


# ---------- 1. Multi-Organization / Tenant Management ----------


@router.get("/organizations")
def list_organizations(
    kind: str = Query(default="", max_length=24),
    status_filter: str = Query(default="", alias="status", max_length=24),
    q: str = Query(default="", max_length=100),
    admin: dict[str, Any] = Depends(require_permission("orgs:manage")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if kind.strip():
        clauses.append("o.kind = ?")
        params.append(kind.strip())
    if status_filter.strip():
        clauses.append("o.status = ?")
        params.append(status_filter.strip())
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(o.name LIKE ? ESCAPE '\\' OR o.code LIKE ? ESCAPE '\\' OR o.contact_name LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw])
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT o.*,
                   (SELECT COUNT(*) FROM users u WHERE u.org_id = o.id) AS member_count,
                   (SELECT COUNT(*) FROM works w JOIN users u ON u.id = w.author_id WHERE u.org_id = o.id AND w.status = 'published') AS work_count
            FROM organizations o
            WHERE {' AND '.join(clauses)}
            ORDER BY CASE o.kind WHEN 'university' THEN 0 WHEN 'college' THEN 1 ELSE 2 END, o.created_at ASC
            """,
            params,
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("/organizations", status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrgUpsertRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("orgs:manage")),
) -> dict[str, Any]:
    now = now_ms()
    oid = f"org-{uuid.uuid4().hex[:8]}"
    code = payload.code.upper()
    with get_conn() as conn:
        if conn.execute("SELECT 1 FROM organizations WHERE upper(code) = ?", (code,)).fetchone():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="组织编码已存在")
        conn.execute(
            """
            INSERT INTO organizations (
                id, code, name, kind, plan_tier, work_quota, member_quota, contact_name, contact_email, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (oid, code, payload.name, payload.kind, payload.planTier, payload.workQuota, payload.memberQuota, payload.contactName, payload.contactEmail, payload.status, now, now),
        )
        record_audit(conn, admin["id"], "org.create", "organization", oid, {"code": code, "name": payload.name}, client_ip=get_client_ip(request))
        row = conn.execute("SELECT * FROM organizations WHERE id = ?", (oid,)).fetchone()
    return {"ok": True, "organization": dict(row)}


@router.patch("/organizations/{org_id}")
def update_organization(
    org_id: str,
    payload: OrgUpsertRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("orgs:manage")),
) -> dict[str, Any]:
    now = now_ms()
    code = payload.code.upper()
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM organizations WHERE id = ?", (org_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="组织不存在")
        if conn.execute("SELECT 1 FROM organizations WHERE upper(code) = ? AND id != ?", (code, org_id)).fetchone():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="组织编码已被其他租户占用")
        conn.execute(
            """
            UPDATE organizations
            SET code=?, name=?, kind=?, plan_tier=?, work_quota=?, member_quota=?, contact_name=?, contact_email=?, status=?, updated_at=?
            WHERE id=?
            """,
            (code, payload.name, payload.kind, payload.planTier, payload.workQuota, payload.memberQuota, payload.contactName, payload.contactEmail, payload.status, now, org_id),
        )
        record_audit(conn, admin["id"], "org.update", "organization", org_id, {"code": code, "status": payload.status, "planTier": payload.planTier}, client_ip=get_client_ip(request))
        row = conn.execute("SELECT * FROM organizations WHERE id = ?", (org_id,)).fetchone()
    return {"ok": True, "organization": dict(row)}


@router.delete("/organizations/{org_id}")
def delete_organization(
    org_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("orgs:manage")),
) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM organizations WHERE id = ?", (org_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="组织不存在")
        member_cnt = conn.execute("SELECT COUNT(*) FROM users WHERE org_id = ?", (org_id,)).fetchone()[0]
        if member_cnt > 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"该组织下仍有 {member_cnt} 名成员，请先迁移成员或停用组织")
        conn.execute("DELETE FROM organizations WHERE id = ?", (org_id,))
        record_audit(conn, admin["id"], "org.delete", "organization", org_id, {}, client_ip=get_client_ip(request))
    return {"ok": True}


# ---------- 2. Fine-Grained RBAC Roles & Permissions ----------


@router.get("/rbac/permissions")
def list_permission_catalog(admin: dict[str, Any] = Depends(require_permission("rbac:manage"))) -> dict[str, Any]:
    return {"items": config.PERMISSIONS_CATALOG}


@router.get("/rbac/roles")
def list_admin_roles(admin: dict[str, Any] = Depends(require_permission("rbac:manage"))) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT r.*,
                   (SELECT COUNT(*) FROM users u WHERE u.role = 'admin' AND (u.admin_role = r.code OR (r.code = 'super_admin' AND u.admin_role = ''))) AS member_count
            FROM admin_roles r ORDER BY r.is_system DESC, r.created_at ASC
            """
        ).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["permissions"] = json.loads(d.pop("permissions_json", "[]") or "[]")
            d["isSystem"] = bool(d["is_system"])
            items.append(d)
    return {"items": items, "catalog": config.PERMISSIONS_CATALOG}


@router.post("/rbac/roles", status_code=status.HTTP_201_CREATED)
def create_admin_role(
    payload: AdminRoleUpsertRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("rbac:manage")),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        if conn.execute("SELECT 1 FROM admin_roles WHERE code = ?", (payload.code,)).fetchone():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="角色编码已存在")
        conn.execute(
            """
            INSERT INTO admin_roles (code, name, description, permissions_json, is_system, created_at, updated_at)
            VALUES (?, ?, ?, ?, 0, ?, ?)
            """,
            (payload.code, payload.name, payload.description, json.dumps(payload.permissions, ensure_ascii=False), now, now),
        )
        record_audit(conn, admin["id"], "rbac.role_create", "admin_role", payload.code, {"permissions": payload.permissions}, client_ip=get_client_ip(request))
    return {"ok": True, "code": payload.code}


@router.patch("/rbac/roles/{role_code}")
def update_admin_role(
    role_code: str,
    payload: AdminRoleUpsertRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("rbac:manage")),
) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM admin_roles WHERE code = ?", (role_code,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
        perms = list(payload.permissions)
        if role_code == "super_admin":
            for req in ("dashboard:view", "rbac:manage", "users:manage", "security:manage"):
                if req not in perms:
                    perms.append(req)
        conn.execute(
            "UPDATE admin_roles SET name = ?, description = ?, permissions_json = ?, updated_at = ? WHERE code = ?",
            (payload.name, payload.description, json.dumps(sorted(set(perms)), ensure_ascii=False), now, role_code),
        )
        record_audit(conn, admin["id"], "rbac.role_update", "admin_role", role_code, {"permissionsCount": len(perms)}, client_ip=get_client_ip(request))
    return {"ok": True}


@router.delete("/rbac/roles/{role_code}")
def delete_admin_role(
    role_code: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("rbac:manage")),
) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT is_system FROM admin_roles WHERE code = ?", (role_code,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="角色不存在")
        if row["is_system"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="内置系统角色不可删除")
        used = conn.execute("SELECT COUNT(*) FROM users WHERE admin_role = ?", (role_code,)).fetchone()[0]
        if used > 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"仍有 {used} 名管理员绑定此角色")
        conn.execute("DELETE FROM admin_roles WHERE code = ?", (role_code,))
        record_audit(conn, admin["id"], "rbac.role_delete", "admin_role", role_code, {}, client_ip=get_client_ip(request))
    return {"ok": True}


# ---------- 3. Live System Settings & Feature Flags ----------


@router.get("/settings")
def list_system_settings(admin: dict[str, Any] = Depends(require_permission("settings:manage"))) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM system_settings ORDER BY group_name, key").fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["value"] = json.loads(d.pop("value_json", "null"))
            items.append(d)
    return {"items": items}


@router.patch("/settings")
def patch_system_settings(
    payload: SystemSettingsPatchRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("settings:manage")),
) -> dict[str, Any]:
    now = now_ms()
    updated_keys: dict[str, Any] = {}
    with get_conn() as conn:
        for key, new_val in payload.values.items():
            row = conn.execute("SELECT value_type FROM system_settings WHERE key = ?", (key,)).fetchone()
            if not row:
                continue
            vtype = row["value_type"]
            if vtype == "boolean":
                coerced: Any = bool(new_val)
            elif vtype == "number":
                try:
                    coerced = int(new_val)
                except (TypeError, ValueError):
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"参数 {key} 必须为整数") from None
                if coerced < 1 or coerced > 86400:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"参数 {key} 数值超出安全范围")
            elif vtype == "list":
                if isinstance(new_val, str):
                    coerced = [s.strip() for s in new_val.replace("，", ",").split(",") if s.strip()][:15]
                elif isinstance(new_val, list):
                    coerced = [str(s).strip() for s in new_val if str(s).strip()][:15]
                else:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"参数 {key} 必须为列表")
            else:
                coerced = str(new_val).strip()[:120]
            conn.execute(
                "UPDATE system_settings SET value_json = ?, updated_by = ?, updated_at = ? WHERE key = ?",
                (json.dumps(coerced, ensure_ascii=False), admin["id"], now, key),
            )
            updated_keys[key] = coerced
        if updated_keys:
            record_audit(conn, admin["id"], "settings.update", "system_settings", "batch", updated_keys, client_ip=get_client_ip(request))
    return {"ok": True, "updated": updated_keys}


# ---------- 4. Operations / SRE Telemetry, DB Backup & Jobs ----------


@router.get("/ops/overview")
def ops_overview(admin: dict[str, Any] = Depends(require_permission("ops:view"))) -> dict[str, Any]:
    now = now_ms()
    since_24h = now - 24 * 3600_000
    db_path = get_db_path()
    wal_path = db_path.with_name(db_path.name + "-wal")
    db_size = db_path.stat().st_size if db_path.is_file() else 0
    wal_size = wal_path.stat().st_size if wal_path.is_file() else 0
    disk = shutil.disk_usage(str(db_path.parent))
    upload_files = list(config.UPLOAD_DIR.glob("*")) if config.UPLOAD_DIR.is_dir() else []
    upload_bytes = sum(f.stat().st_size for f in upload_files if f.is_file())

    with get_conn() as conn:
        rows_24h = conn.execute(
            "SELECT method, path, status_code, latency_ms, client_ip, request_id, created_at FROM request_metrics WHERE created_at >= ? ORDER BY created_at DESC LIMIT 2000",
            (since_24h,),
        ).fetchall()
        latencies = [float(r["latency_ms"]) for r in rows_24h]
        status_buckets = {"2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0}
        by_endpoint: dict[str, dict[str, Any]] = {}
        hourly: dict[str, dict[str, Any]] = {}
        for offset in range(11, -1, -1):
            dt = datetime.fromtimestamp((now - offset * 3600_000) / 1000.0, tz=timezone.utc)
            label = dt.strftime("%H:00")
            hourly[label] = {"hour": label, "requests": 0, "errors": 0}

        for r in rows_24h:
            sc = int(r["status_code"])
            if 200 <= sc < 300:
                status_buckets["2xx"] += 1
            elif 300 <= sc < 400:
                status_buckets["3xx"] += 1
            elif 400 <= sc < 500:
                status_buckets["4xx"] += 1
            else:
                status_buckets["5xx"] += 1
            ep_key = f"{r['method']} {r['path']}"
            ep = by_endpoint.setdefault(ep_key, {"endpoint": ep_key, "count": 0, "errors": 0, "latencies": []})
            ep["count"] += 1
            if sc >= 400:
                ep["errors"] += 1
            ep["latencies"].append(float(r["latency_ms"]))
            h_label = datetime.fromtimestamp(int(r["created_at"]) / 1000.0, tz=timezone.utc).strftime("%H:00")
            if h_label in hourly:
                hourly[h_label]["requests"] += 1
                if sc >= 400:
                    hourly[h_label]["errors"] += 1

        top_endpoints = sorted(
            [
                {
                    "endpoint": v["endpoint"],
                    "count": v["count"],
                    "errors": v["errors"],
                    "avgMs": round(sum(v["latencies"]) / len(v["latencies"]), 2),
                    "p95Ms": _percentile(v["latencies"], 95),
                }
                for v in by_endpoint.values()
            ],
            key=lambda x: (-x["p95Ms"], -x["count"]),
        )[:10]

        recent_requests = [
            {
                "requestId": r["request_id"],
                "method": r["method"],
                "path": r["path"],
                "statusCode": r["status_code"],
                "latencyMs": round(float(r["latency_ms"]), 2),
                "clientIp": r["client_ip"],
                "createdAt": r["created_at"],
            }
            for r in rows_24h[:30]
        ]

    total_req = len(rows_24h)
    error_cnt = status_buckets["5xx"]
    return {
        "runtime": {
            "pid": os.getpid(),
            "uptimeSeconds": int(time.time() - _PROCESS_START_TS),
            "pythonVersion": platform.python_version(),
            "sqliteVersion": sqlite3.sqlite_version,
            "osPlatform": f"{platform.system()} {platform.release()}",
            "bindEndpoint": f"{config.HOST}:{config.PORT}",
            "dbSizeBytes": db_size,
            "walSizeBytes": wal_size,
            "uploadCount": len(upload_files),
            "uploadBytes": upload_bytes,
            "diskFreeGb": round(disk.free / (1024**3), 2),
            "diskTotalGb": round(disk.total / (1024**3), 2),
            "diskUsedPct": round((disk.used / disk.total) * 100, 1) if disk.total else 0,
        },
        "telemetry": {
            "total24h": total_req,
            "error5xx24h": error_cnt,
            "errorRatePct": round((error_cnt / total_req) * 100, 2) if total_req else 0.0,
            "avgMs": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            "p50Ms": _percentile(latencies, 50),
            "p95Ms": _percentile(latencies, 95),
            "p99Ms": _percentile(latencies, 99),
            "statusBuckets": status_buckets,
            "hourly": list(hourly.values()),
            "topEndpoints": top_endpoints,
            "recentRequests": recent_requests,
        },
    }


@router.get("/ops/database")
def ops_database_info(admin: dict[str, Any] = Depends(require_permission("ops:view"))) -> dict[str, Any]:
    db_path = get_db_path()
    with get_conn() as conn:
        table_rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        tables = []
        for tr in table_rows:
            tname = tr["name"]
            cnt = conn.execute(f'SELECT COUNT(*) FROM "{tname}"').fetchone()[0]
            tables.append({"name": tname, "rows": cnt})
        journal_mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        page_count = conn.execute("PRAGMA page_count;").fetchone()[0]
        page_size = conn.execute("PRAGMA page_size;").fetchone()[0]

    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backups = []
    for f in sorted(config.BACKUP_DIR.glob("planet-*.db"), key=lambda p: p.stat().st_mtime, reverse=True):
        st = f.stat()
        backups.append({"filename": f.name, "sizeBytes": st.st_size, "createdAt": int(st.st_mtime * 1000)})

    return {
        "dbPath": str(db_path),
        "journalMode": journal_mode,
        "pageCount": page_count,
        "pageSize": page_size,
        "sizeBytes": db_path.stat().st_size if db_path.is_file() else 0,
        "tables": tables,
        "backups": backups[:30],
    }


def _create_hot_backup() -> tuple[str, int]:
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    suffix = uuid.uuid4().hex[:4]
    filename = f"planet-{stamp}-{suffix}.db"
    dest_path = config.BACKUP_DIR / filename
    src_conn = sqlite3.connect(str(get_db_path()))
    dst_conn = sqlite3.connect(str(dest_path))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()
    return filename, dest_path.stat().st_size


@router.post("/ops/database/backup", status_code=status.HTTP_201_CREATED)
def ops_database_backup(
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("ops:maintain")),
) -> dict[str, Any]:
    filename, size_bytes = _create_hot_backup()
    with get_conn() as conn:
        record_audit(conn, admin["id"], "ops.db_backup", "database", filename, {"sizeBytes": size_bytes}, client_ip=get_client_ip(request))
    return {"ok": True, "filename": filename, "sizeBytes": size_bytes}


@router.get("/ops/database/backups/{filename}")
def ops_download_backup(
    filename: str,
    admin: dict[str, Any] = Depends(require_permission("ops:maintain")),
) -> FileResponse:
    if not _BACKUP_NAME_RE.match(filename):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="非法备份文件名")
    target = (config.BACKUP_DIR / filename).resolve()
    if target.parent != config.BACKUP_DIR.resolve() or not target.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="备份文件不存在")
    return FileResponse(path=target, filename=filename, media_type="application/octet-stream")


@router.post("/ops/database/maintenance")
def ops_database_maintenance(
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("ops:maintain")),
) -> dict[str, Any]:
    with get_conn() as conn:
        cp = conn.execute("PRAGMA wal_checkpoint(TRUNCATE);").fetchone()
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        result = {
            "walCheckpoint": {"busy": cp[0], "logPages": cp[1], "checkpointedPages": cp[2]} if cp else {},
            "integrityCheck": integrity,
        }
        record_audit(conn, admin["id"], "ops.db_maintenance", "database", "planet.db", result, client_ip=get_client_ip(request))
    return {"ok": True, **result}


@router.get("/ops/jobs")
def ops_list_jobs(admin: dict[str, Any] = Depends(require_permission("ops:view"))) -> dict[str, Any]:
    with get_conn() as conn:
        jobs = [dict(j) for j in conn.execute("SELECT * FROM ops_jobs ORDER BY job_key").fetchall()]
        runs = [
            {
                "id": r["id"],
                "jobKey": r["job_key"],
                "triggerBy": r["trigger_by"],
                "status": r["status"],
                "durationMs": r["duration_ms"],
                "summary": r["summary"],
                "detail": json.loads(r["detail_json"] or "{}"),
                "createdAt": r["created_at"],
            }
            for r in conn.execute("SELECT * FROM ops_job_runs ORDER BY created_at DESC LIMIT 30").fetchall()
        ]
    return {"jobs": jobs, "runs": runs}


@router.post("/ops/jobs/{job_key}/run")
def ops_run_job(
    job_key: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("ops:maintain")),
) -> dict[str, Any]:
    t0 = time.perf_counter()
    now = now_ms()
    summary = ""
    detail: dict[str, Any] = {}
    with get_conn() as conn:
        job = conn.execute("SELECT * FROM ops_jobs WHERE job_key = ?", (job_key,)).fetchone()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="运维作业不存在")

    if job_key == "db_hot_backup":
        fname, fsize = _create_hot_backup()
        summary = f"热备份完成：{fname}（{round(fsize / 1024, 1)} KB）"
        detail = {"filename": fname, "sizeBytes": fsize}
    elif job_key == "db_wal_checkpoint":
        with get_conn() as conn:
            cp = conn.execute("PRAGMA wal_checkpoint(TRUNCATE);").fetchone()
            integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        summary = f"WAL 压缩完成，完整性校验：{integrity}"
        detail = {"checkpoint": list(cp) if cp else [], "integrity": integrity}
    elif job_key == "session_cleanup":
        cutoff_sess = now - 7 * 86400_000
        cutoff_metrics = now - 30 * 86400_000
        with get_conn() as conn:
            c1 = conn.execute(
                "DELETE FROM user_sessions WHERE (revoked_at IS NOT NULL AND revoked_at < ?) OR expires_at < ?",
                (cutoff_sess, cutoff_sess),
            ).rowcount
            c2 = conn.execute("DELETE FROM request_metrics WHERE created_at < ?", (cutoff_metrics,)).rowcount
        summary = f"清理过期会话 {c1} 条、归档过期指标 {c2} 条"
        detail = {"sessionsPurged": c1, "metricsPurged": c2}
    elif job_key == "heat_recalculate":
        with get_conn() as conn:
            rows = conn.execute("SELECT id FROM works WHERE status = 'published'").fetchall()
            recalculated = 0
            for r in rows:
                wid = r["id"]
                likes = conn.execute("SELECT COUNT(*) FROM work_likes WHERE work_id = ?", (wid,)).fetchone()[0]
                saves = conn.execute("SELECT COUNT(*) FROM work_saves WHERE work_id = ?", (wid,)).fetchone()[0]
                trials = conn.execute("SELECT COALESCE(SUM(trial_count), 0) FROM work_trials WHERE work_id = ?", (wid,)).fetchone()[0]
                min_heat = likes * 2 + saves * 3 + trials * 4
                conn.execute("UPDATE works SET heat_7d = MAX(heat_7d, ?), updated_at = ? WHERE id = ?", (min_heat, now, wid))
                recalculated += 1
        summary = f"已重算 {recalculated} 件已发布作品的 7 日热度基准"
        detail = {"worksRecalculated": recalculated}
    elif job_key == "security_self_audit":
        report = run_full_security_audit(request.app)
        s = report["summary"]
        summary = f"安全评分 {report['score']} 分；扫描 {s['totalEndpoints']} 接口（违规 {s['failedEndpoints']}）"
        detail = {"score": report["score"], "summary": s}
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="未注册的作业执行器")

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE ops_jobs
            SET last_run_at = ?, last_status = 'success', last_duration_ms = ?, last_summary = ?, run_count = run_count + 1
            WHERE job_key = ?
            """,
            (now, duration_ms, summary, job_key),
        )
        conn.execute(
            """
            INSERT INTO ops_job_runs (job_key, trigger_by, status, duration_ms, summary, detail_json, created_at)
            VALUES (?, ?, 'success', ?, ?, ?, ?)
            """,
            (job_key, admin["username"], duration_ms, summary, json.dumps(detail, ensure_ascii=False), now),
        )
        record_audit(conn, admin["id"], "ops.job_run", "ops_job", job_key, {"durationMs": duration_ms, "summary": summary}, client_ip=get_client_ip(request))
    return {"ok": True, "jobKey": job_key, "durationMs": duration_ms, "summary": summary, "detail": detail}


# ---------- 5. Security Center: Live Port Audit, Logins, Sessions, IP Rules & API Keys ----------


@router.get("/security/audit")
def security_live_audit(
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("security:view")),
) -> dict[str, Any]:
    return run_full_security_audit(request.app)


@router.get("/security/login-events")
def security_login_events(
    success: str = Query(default="", max_length=8),
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, alias="pageSize", ge=1, le=100),
    admin: dict[str, Any] = Depends(require_permission("security:view")),
) -> dict[str, Any]:
    clauses = ["1 = 1"]
    params: list[Any] = []
    if success in ("1", "true"):
        clauses.append("success = 1")
    elif success in ("0", "false"):
        clauses.append("success = 0")
    if q.strip():
        kw = f"%{escape_like(q.strip())}%"
        clauses.append("(username LIKE ? ESCAPE '\\' OR client_ip LIKE ? ESCAPE '\\' OR reason LIKE ? ESCAPE '\\')")
        params.extend([kw, kw, kw])
    where_sql = " AND ".join(clauses)
    offset = (page - 1) * page_size
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM login_events WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM login_events WHERE {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
            [*params, page_size, offset],
        ).fetchall()
    return {"total": total, "page": page, "pageSize": page_size, "items": [dict(r) for r in rows]}


@router.post("/security/unlock-login")
def security_unlock_login(
    payload: UnlockLoginRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("security:manage")),
) -> dict[str, Any]:
    uname = payload.username.strip().lower()
    ip = payload.clientIp.strip()
    with get_conn() as conn:
        if ip:
            cur = conn.execute("DELETE FROM login_events WHERE lower(username) = ? AND client_ip = ? AND success = 0", (uname, ip))
        else:
            cur = conn.execute("DELETE FROM login_events WHERE lower(username) = ? AND success = 0", (uname,))
        record_audit(conn, admin["id"], "security.unlock_login", "user", uname, {"clientIp": ip, "cleared": cur.rowcount}, client_ip=get_client_ip(request))
    return {"ok": True, "cleared": cur.rowcount}


@router.get("/security/sessions")
def security_list_sessions(admin: dict[str, Any] = Depends(require_permission("security:view"))) -> dict[str, Any]:
    now = now_ms()
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT s.jti, s.user_id, s.client_ip, s.user_agent, s.created_at, s.last_seen_at, s.expires_at,
                   u.username, u.name, u.role, u.admin_role
            FROM user_sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.revoked_at IS NULL AND s.expires_at > ?
            ORDER BY s.last_seen_at DESC LIMIT 100
            """,
            (now,),
        ).fetchall()
    current_jti = admin.get("_jti", "")
    items = [{**dict(r), "isCurrent": r["jti"] == current_jti} for r in rows]
    return {"items": items}


@router.delete("/security/sessions/{jti}")
def security_revoke_session(
    jti: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("security:manage")),
) -> dict[str, Any]:
    if jti == admin.get("_jti"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能在此强制踢出当前正在使用的会话，请使用右上角退出登录")
    now = now_ms()
    with get_conn() as conn:
        row = conn.execute("SELECT user_id FROM user_sessions WHERE jti = ?", (jti,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="会话不存在")
        conn.execute("UPDATE user_sessions SET revoked_at = ? WHERE jti = ?", (now, jti))
        record_audit(conn, admin["id"], "security.session_revoke", "session", jti, {"userId": row["user_id"]}, client_ip=get_client_ip(request))
    return {"ok": True}


@router.get("/security/ip-rules")
def security_list_ip_rules(admin: dict[str, Any] = Depends(require_permission("security:view"))) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM ip_rules ORDER BY created_at DESC LIMIT 100").fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("/security/ip-rules", status_code=status.HTTP_201_CREATED)
def security_create_ip_rule(
    payload: IpRuleCreateRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("security:manage")),
) -> dict[str, Any]:
    pattern = payload.ipPattern.strip()
    try:
        if "/" in pattern:
            ipaddress.ip_network(pattern, strict=False)
        else:
            ipaddress.ip_address(pattern)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="请输入合法的 IPv4/IPv6 地址或 CIDR 网段") from None

    my_ip = get_client_ip(request)
    if payload.ruleType == "deny" and ip_matches(my_ip, pattern):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"为防止自锁，禁止直接封禁当前管理端来源 IP（{my_ip}）")

    now = now_ms()
    rid = f"ipr-{uuid.uuid4().hex[:8]}"
    expires_at = (now + payload.ttlHours * 3600_000) if payload.ttlHours else None
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO ip_rules (id, ip_pattern, rule_type, scope, reason, is_active, expires_at, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?)
            """,
            (rid, pattern, payload.ruleType, payload.scope, payload.reason, expires_at, admin["id"], now),
        )
        record_audit(conn, admin["id"], "security.ip_rule_create", "ip_rule", rid, {"ip": pattern, "type": payload.ruleType, "scope": payload.scope}, client_ip=my_ip)
        row = conn.execute("SELECT * FROM ip_rules WHERE id = ?", (rid,)).fetchone()
    return {"ok": True, "rule": dict(row)}


@router.delete("/security/ip-rules/{rule_id}")
def security_delete_ip_rule(
    rule_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("security:manage")),
) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM ip_rules WHERE id = ?", (rule_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="IP 规则不存在")
        conn.execute("DELETE FROM ip_rules WHERE id = ?", (rule_id,))
        record_audit(conn, admin["id"], "security.ip_rule_delete", "ip_rule", rule_id, {}, client_ip=get_client_ip(request))
    return {"ok": True}


@router.get("/security/api-keys")
def security_list_api_keys(admin: dict[str, Any] = Depends(require_permission("security:view"))) -> dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, key_prefix, scopes_json, status, created_by, last_used_at, expires_at, created_at FROM api_keys ORDER BY created_at DESC"
        ).fetchall()
        items = []
        for r in rows:
            d = dict(r)
            d["scopes"] = json.loads(d.pop("scopes_json", "[]") or "[]")
            items.append(d)
    return {"items": items}


@router.post("/security/api-keys", status_code=status.HTTP_201_CREATED)
def security_create_api_key(
    payload: ApiKeyCreateRequest,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("security:manage")),
) -> dict[str, Any]:
    raw_key, prefix, key_hash = generate_api_key()
    now = now_ms()
    kid = f"key-{uuid.uuid4().hex[:8]}"
    expires_at = (now + payload.ttlDays * 86400_000) if payload.ttlDays else None
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO api_keys (id, name, key_prefix, key_hash, scopes_json, status, created_by, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?)
            """,
            (kid, payload.name, prefix, key_hash, json.dumps(payload.scopes, ensure_ascii=False), admin["id"], expires_at, now),
        )
        record_audit(conn, admin["id"], "security.api_key_create", "api_key", kid, {"name": payload.name, "scopes": payload.scopes}, client_ip=get_client_ip(request))
    return {"ok": True, "id": kid, "keyPrefix": prefix, "plainTextKey": raw_key, "expiresAt": expires_at}


@router.delete("/security/api-keys/{key_id}")
def security_revoke_api_key(
    key_id: str,
    request: Request,
    admin: dict[str, Any] = Depends(require_permission("security:manage")),
) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM api_keys WHERE id = ?", (key_id,)).fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API Key 不存在")
        conn.execute("UPDATE api_keys SET status = 'revoked' WHERE id = ?", (key_id,))
        record_audit(conn, admin["id"], "security.api_key_revoke", "api_key", key_id, {}, client_ip=get_client_ip(request))
    return {"ok": True}
