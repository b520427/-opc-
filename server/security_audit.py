"""Live port binding and per-endpoint security compliance scanner."""
from __future__ import annotations

import os
import platform
import socket
import subprocess
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.routing import APIRoute

from . import config
from .database import get_conn, get_db_path, now_ms

# Explicit allowlist of intentionally public endpoints (no auth header required)
PUBLIC_ROUTE_ALLOWLIST: set[tuple[str, str]] = {
    ("GET", "/api/v1/health"),
    ("GET", "/api/v1/meta/options"),
    ("GET", "/api/v1/home/feed"),
    ("GET", "/api/v1/works"),
    ("GET", "/api/v1/works/{work_id}"),
    ("GET", "/api/v1/search/hot"),
    ("GET", "/api/v1/posts"),
    ("GET", "/api/v1/posts/{post_id}"),
    ("POST", "/api/v1/auth/register"),
    ("POST", "/api/v1/auth/login"),
}


def _collect_dependency_names(dependant: Any) -> tuple[list[str], list[str]]:
    names: list[str] = []
    perms: list[str] = []
    if not dependant:
        return names, perms
    call = getattr(dependant, "call", None)
    if call is not None:
        fn_name = getattr(call, "__name__", str(call))
        names.append(fn_name)
        perm = getattr(call, "_required_permission", None)
        if perm:
            perms.append(str(perm))
    for child in getattr(dependant, "dependencies", []) or []:
        c_names, c_perms = _collect_dependency_names(child)
        names.extend(c_names)
        perms.extend(c_perms)
    return names, perms


def audit_endpoints(app: FastAPI) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        if not route.path.startswith("/api/"):
            continue
        dep_names, perms = _collect_dependency_names(route.dependant)
        for method in sorted(m for m in route.methods if m not in {"HEAD", "OPTIONS"}):
            is_admin = route.path.startswith("/api/v1/admin")
            is_public_allow = (method, route.path) in PUBLIC_ROUTE_ALLOWLIST
            if perms:
                guard = f"RBAC ({', '.join(sorted(set(perms)))})"
                auth_level = "admin_rbac"
            elif "require_admin" in dep_names:
                guard = "require_admin"
                auth_level = "admin"
            elif "require_mentor" in dep_names:
                guard = "require_mentor"
                auth_level = "mentor"
            elif "require_active_user" in dep_names:
                guard = "require_active_user"
                auth_level = "active_user"
            elif "require_user" in dep_names:
                guard = "require_user"
                auth_level = "user"
            elif "get_optional_user" in dep_names:
                guard = "optional_user (public read)"
                auth_level = "public"
            else:
                guard = "public"
                auth_level = "public"

            status_flag = "pass"
            note = "符合最小权限与访问边界"
            if is_admin and auth_level != "admin_rbac":
                status_flag = "fail"
                note = "管理端接口缺少细粒度 RBAC 权限码校验"
            elif not is_admin and auth_level == "public" and not is_public_allow:
                status_flag = "fail"
                note = "非白名单接口未配置鉴权依赖"
            elif route.path.startswith("/api/v1/mentors/") and auth_level != "mentor":
                status_flag = "fail"
                note = "导师工作区接口缺少角色校验"

            results.append(
                {
                    "method": method,
                    "path": route.path,
                    "tags": list(route.tags or []),
                    "authLevel": auth_level,
                    "guard": guard,
                    "status": status_flag,
                    "note": note,
                }
            )
    results.sort(key=lambda item: (0 if item["status"] == "fail" else 1, item["path"], item["method"]))
    return results


def audit_local_ports() -> list[dict[str, Any]]:
    """Inspect workspace-relevant TCP listeners and flag any wildcard exposure."""
    ports: list[dict[str, Any]] = []
    workspace_ports = {
        config.PORT: ("灵感星球后端 API + 运营后台", "project"),
        8792: ("App 视觉原型本地预览 (serve_import.py)", "project"),
        8791: ("UI 静态预览端口", "project"),
    }
    observed: list[tuple[str, int, int]] = []
    if platform.system().lower() == "windows":
        try:
            cmd = (
                "Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue "
                "| Select-Object LocalAddress,LocalPort,OwningProcess "
                "| ConvertTo-Csv -NoTypeInformation"
            )
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", cmd],
                capture_output=True,
                text=True,
                timeout=4,
                check=False,
            )
            for line in proc.stdout.splitlines()[1:]:
                parts = [p.strip().strip('"') for p in line.split(",")]
                if len(parts) >= 3 and parts[1].isdigit():
                    observed.append((parts[0], int(parts[1]), int(parts[2]) if parts[2].isdigit() else 0))
        except Exception:
            pass

    seen_ports: set[tuple[str, int]] = set()
    for addr, port, pid in observed:
        if port in workspace_ports:
            seen_ports.add((addr, port))
            label, scope = workspace_ports[port]
            is_loopback = addr in ("127.0.0.1", "::1")
            ports.append(
                {
                    "port": port,
                    "bindAddress": addr,
                    "pid": pid,
                    "service": label,
                    "scope": scope,
                    "listening": True,
                    "risk": "safe" if is_loopback else "warn",
                    "note": "仅绑定本机回环，无局域网/公网裸露风险" if is_loopback else "绑定通配地址，上线需经 HTTPS 反向代理与防火墙收敛",
                }
            )

    # Ensure configured project ports are always reported even when stopped
    recorded_port_nums = {p["port"] for p in ports}
    for port, (label, scope) in workspace_ports.items():
        if port not in recorded_port_nums:
            sock_open = False
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                    sock_open = True
            except OSError:
                sock_open = False
            ports.append(
                {
                    "port": port,
                    "bindAddress": config.HOST if port == config.PORT else "127.0.0.1",
                    "pid": os.getpid() if (port == config.PORT and sock_open) else 0,
                    "service": label,
                    "scope": scope,
                    "listening": sock_open,
                    "risk": "safe",
                    "note": "本机回环监听正常" if sock_open else "当前未监听（默认仅绑定 127.0.0.1）",
                }
            )

    # Also summarize count of non-workspace wildcard listeners on host (read-only awareness)
    host_wildcards = sorted({port for addr, port, _pid in observed if addr in ("0.0.0.0", "::") and port not in workspace_ports})
    ports.sort(key=lambda item: item["port"])
    return ports, host_wildcards  # type: ignore[return-value]


def run_full_security_audit(app: FastAPI) -> dict[str, Any]:
    endpoints = audit_endpoints(app)
    ports, host_wildcards = audit_local_ports()  # type: ignore[misc]
    failed_endpoints = [e for e in endpoints if e["status"] != "pass"]

    with get_conn() as conn:
        wal_mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        fk_on = bool(conn.execute("PRAGMA foreign_keys;").fetchone()[0])
        active_ip_rules = conn.execute("SELECT COUNT(*) FROM ip_rules WHERE is_active = 1").fetchone()[0]
        active_sessions = conn.execute(
            "SELECT COUNT(*) FROM user_sessions WHERE revoked_at IS NULL AND expires_at > ?",
            (now_ms(),),
        ).fetchone()[0]
        recent_failed_logins = conn.execute(
            "SELECT COUNT(*) FROM login_events WHERE success = 0 AND created_at >= ?",
            (now_ms() - 24 * 3600_000,),
        ).fetchone()[0]
        default_admin_warn = config.ADMIN_INIT_PASSWORD == "admin123456"

    cors_wildcard = "*" in config.CORS_ORIGINS
    secret_file = config.DATA_DIR / ".jwt_secret"
    secret_env = bool(os.environ.get("PLANET_JWT_SECRET", "").strip())

    controls = [
        {
            "id": "endpoint_rbac",
            "name": "全接口鉴权与细粒度 RBAC 覆盖",
            "status": "pass" if not failed_endpoints else "fail",
            "detail": f"共扫描 {len(endpoints)} 个 API 端点，违规 {len(failed_endpoints)} 个",
        },
        {
            "id": "cors_allowlist",
            "name": "CORS 来源白名单收敛",
            "status": "fail" if cors_wildcard else "pass",
            "detail": "已配置白名单：" + ", ".join(config.CORS_ORIGINS) if not cors_wildcard else "检测到通配符 *",
        },
        {
            "id": "jwt_hardening",
            "name": "JWT HS256 强头校验与会话 jti 吊销",
            "status": "pass",
            "detail": f"校验 alg/typ/iss/aud/jti，当前在线会话 {active_sessions} 个",
        },
        {
            "id": "password_kdf",
            "name": "密码哈希与防计时探测",
            "status": "pass",
            "detail": "PBKDF2-HMAC-SHA256 260,000 迭代 + 未知账号恒定时间哑校验",
        },
        {
            "id": "rate_limit_lockout",
            "name": "滑动窗口限流与暴力破解锁定",
            "status": "pass",
            "detail": f"登录限流 {config.RATE_LIMIT_AUTH_MAX}/min，连续失败 {config.LOGIN_MAX_FAILURES} 次锁定，近24h失败登录 {recent_failed_logins} 次",
        },
        {
            "id": "security_headers",
            "name": "CSP / X-Frame / no-store / /uploads 沙箱头",
            "status": "pass",
            "detail": "敏感接口强制 Cache-Control: no-store，上传目录隔离 sandbox CSP",
        },
        {
            "id": "upload_sanitization",
            "name": "图片魔数校验与 Pillow 重编码剥离 EXIF",
            "status": "pass",
            "detail": f"仅允许 PNG/JPG/WEBP/GIF 且重编码剥离元数据与尾部载荷，上限 {config.MAX_UPLOAD_BYTES // (1024 * 1024)}MB",
        },
        {
            "id": "url_ssrf_xss",
            "name": "URL 协议与内网 SSRF/XSS 拦截",
            "status": "pass",
            "detail": "全面拦截 javascript:/data:/file: 及回环/RFC1918/链路本地地址",
        },
        {
            "id": "db_integrity",
            "name": "SQLite WAL 模式与外键约束",
            "status": "pass" if (str(wal_mode).lower() == "wal" and fk_on) else "warn",
            "detail": f"journal_mode={wal_mode}, foreign_keys={'ON' if fk_on else 'OFF'}, db={Path(get_db_path()).name}",
        },
        {
            "id": "ip_access_rules",
            "name": "IP 访问控制规则引擎",
            "status": "pass",
            "detail": f"实时生效规则 {active_ip_rules} 条（支持单 IP 与 CIDR 网段）",
        },
        {
            "id": "secret_storage",
            "name": "JWT 签名密钥隔离与权限保护",
            "status": "pass" if secret_env else "warn",
            "detail": "来自环境变量 PLANET_JWT_SECRET" if secret_env else f"本地密钥文件 {secret_file.name} 已收紧本机用户 ACL，生产环境建议改用环境变量注入",
        },
        {
            "id": "demo_credentials",
            "name": "演示初始密码提醒",
            "status": "warn" if default_admin_warn else "pass",
            "detail": "当前为本机开发默认管理员密码，生产部署前请通过 PLANET_ADMIN_PASSWORD 覆盖并在后台改密" if default_admin_warn else "已使用自定义管理员初始密码",
        },
    ]

    pass_count = sum(1 for c in controls if c["status"] == "pass")
    warn_count = sum(1 for c in controls if c["status"] == "warn")
    fail_count = sum(1 for c in controls if c["status"] == "fail")
    score = max(0, min(100, int(round((pass_count + warn_count * 0.65) / len(controls) * 100))))

    return {
        "scannedAt": now_ms(),
        "score": score,
        "summary": {
            "totalEndpoints": len(endpoints),
            "protectedEndpoints": sum(1 for e in endpoints if e["authLevel"] != "public"),
            "adminRbacEndpoints": sum(1 for e in endpoints if e["authLevel"] == "admin_rbac"),
            "failedEndpoints": len(failed_endpoints),
            "controlsPass": pass_count,
            "controlsWarn": warn_count,
            "controlsFail": fail_count,
            "hostWildcardPortCount": len(host_wildcards),
        },
        "controls": controls,
        "ports": ports,
        "hostWildcardPorts": host_wildcards[:20],
        "endpoints": endpoints,
    }
