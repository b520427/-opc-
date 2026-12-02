"""FastAPI application entrypoint for Inspiration Planet Backend & Admin Console."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .database import init_db
from .routers import admin, auth, community, uploads, works
from .seed import seed_if_empty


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
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response: Response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        return response

    app.include_router(auth.router)
    app.include_router(works.router)
    app.include_router(community.router)
    app.include_router(uploads.router)
    app.include_router(admin.router)

    @app.get("/api/v1/health", tags=["system"])
    def health() -> dict[str, Any]:
        return {"status": "ok", "service": "inspiration-planet-api", "version": "1.0.0"}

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
