"""FastAPI application entrypoint with enterprise security, rate limiting, and SRE telemetry."""
from __future__ import annotations

from contextlib import asynccontextmanager
import re
import time
import uuid
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .database import get_conn, get_setting, init_db, now_ms
from .routers import admin, admin_enterprise, auth, community, uploads, works
from .security import get_client_ip, is_ip_blocked, rate_limiter
from .seed import seed_if_empty

_REQ_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,48}$")

@asynccontextmanager
async def lifespan(_app: FastAPI):
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    seed_if_empty()
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="灵感星球 · 后端 API 服务",
        description="面向原生 Android App、后台管理系统及未来独立 Web 端的统一 RESTful API 服务。",
        version="2.0.0",
        docs_url="/docs" if config.ENABLE_DOCS else None,
        redoc_url="/redoc" if config.ENABLE_DOCS else None,
        openapi_url="/openapi.json" if config.ENABLE_DOCS else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def enterprise_security_and_telemetry(request: Request, call_next):
        raw_req_id = (request.headers.get("X-Request-ID") or "").strip()
        req_id = raw_req_id if _REQ_ID_RE.match(raw_req_id) else uuid.uuid4().hex[:12]
        client_ip = get_client_ip(request)
        path = request.url.path
        is_admin_path = path.startswith("/api/v1/admin") or path.startswith("/admin")
        t0 = time.perf_counter()

        def _apply_headers(resp: Response) -> Response:
            resp.headers["X-Request-ID"] = req_id
            resp.headers.setdefault("X-Content-Type-Options", "nosniff")
            resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
            resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            if path.startswith("/uploads/"):
                resp.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
                resp.headers["X-Frame-Options"] = "DENY"
                resp.headers.setdefault("Cache-Control", "public, max-age=86400")
            elif path.startswith("/admin"):
                resp.headers["X-Frame-Options"] = "DENY"
                resp.headers["Content-Security-Policy"] = (
                    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                    "img-src 'self' data: https:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
                )
                if path in ("/admin", "/admin/"):
                    resp.headers["Cache-Control"] = "no-store"
            else:
                resp.headers.setdefault("X-Frame-Options", "DENY")
            if (
                path.startswith("/api/v1/admin")
                or path.startswith("/api/v1/auth")
                or path.startswith("/api/v1/me")
                or path.startswith("/api/v1/messages")
                or path.startswith("/api/v1/certifications")
            ):
                resp.headers["Cache-Control"] = "no-store, private"
                resp.headers["Pragma"] = "no-cache"
            return resp

        # 1. Live IP Access Rules enforcement
        try:
            with get_conn() as conn:
                deny_reason = is_ip_blocked(conn, client_ip, is_admin_path)
                maintenance = bool(get_setting(conn, "maintenance_mode", False))
        except Exception:
            deny_reason = None
            maintenance = False

        if deny_reason:
            return _apply_headers(JSONResponse(status_code=403, content={"detail": deny_reason}))

        # 2. Maintenance Mode guard (Admin console, auth login, and health stay accessible)
        if (
            maintenance
            and path.startswith("/api/v1/")
            and not path.startswith("/api/v1/admin")
            and path not in ("/api/v1/health", "/api/v1/auth/login", "/api/v1/auth/logout")
        ):
            return _apply_headers(
                JSONResponse(status_code=503, content={"detail": "平台正在维护升级，请稍后再试"})
            )

        # 3. Sliding-Window Rate Limiting
        if path.startswith("/api/v1/"):
            if path in ("/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/change-password"):
                bucket, limit = f"auth:{client_ip}", config.RATE_LIMIT_AUTH_MAX
            elif path == "/api/v1/uploads":
                bucket, limit = f"upload:{client_ip}", config.RATE_LIMIT_UPLOAD_MAX
            else:
                bucket, limit = f"api:{client_ip}", config.RATE_LIMIT_DEFAULT_MAX
            allowed, retry_after = rate_limiter.allow(bucket, limit, config.RATE_LIMIT_WINDOW_SECONDS)
            if not allowed:
                resp_429 = JSONResponse(
                    status_code=429,
                    content={"detail": f"请求过于频繁，请 {retry_after} 秒后再试"},
                    headers={"Retry-After": str(retry_after)},
                )
                return _apply_headers(resp_429)

        response: Response = await call_next(request)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        # 4. Real-time API Request Telemetry
        if path.startswith("/api/v1/") and path != "/api/v1/admin/ops/overview":
            try:
                with get_conn() as conn:
                    conn.execute(
                        """
                        INSERT INTO request_metrics (request_id, method, path, status_code, latency_ms, client_ip, user_id, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, '', ?)
                        """,
                        (req_id, request.method, path[:120], response.status_code, latency_ms, client_ip[:64], now_ms()),
                    )
            except Exception:
                pass

        return _apply_headers(response)

    app.include_router(auth.router)
    app.include_router(works.router)
    app.include_router(community.router)
    app.include_router(uploads.router)
    app.include_router(admin.router)
    app.include_router(admin_enterprise.router)

    @app.get("/api/v1/health", tags=["system"])
    def health() -> dict[str, Any]:
        return {"status": "ok", "service": "inspiration-planet-api", "version": "2.0.0"}

    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=str(config.UPLOAD_DIR)), name="uploads")

    if config.ADMIN_DIR.is_dir():
        app.mount("/admin/static", StaticFiles(directory=str(config.ADMIN_DIR)), name="admin-static")

        @app.get("/admin", include_in_schema=False)
        @app.get("/admin/", include_in_schema=False)
        def admin_index():
            return FileResponse(config.ADMIN_DIR / "index.html")

    @app.get("/", include_in_schema=False)
    def root_redirect():
        return RedirectResponse(url="/admin")

    return app


app = create_app()
