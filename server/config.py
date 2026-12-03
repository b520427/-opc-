"""Configuration for the Inspiration Planet FastAPI backend."""
from __future__ import annotations

from functools import lru_cache
import os
import platform
import secrets
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("PLANET_DATA_DIR", str(SERVER_DIR / "data")))
BACKUP_DIR = DATA_DIR / "backups"
UPLOAD_DIR = Path(os.environ.get("PLANET_UPLOAD_DIR", str(SERVER_DIR / "uploads")))
ADMIN_DIR = REPO_ROOT / "admin"
UI_SRC_DIR = REPO_ROOT / "ui" / "src"
UI_ASSETS_DIR = REPO_ROOT / "ui" / "assets"

DB_PATH = Path(os.environ.get("PLANET_DB_PATH", str(DATA_DIR / "planet.db")))
HOST = os.environ.get("PLANET_HOST", "127.0.0.1")
PORT = int(os.environ.get("PLANET_PORT", "8000"))
TOKEN_TTL_SECONDS = int(os.environ.get("PLANET_TOKEN_TTL", str(7 * 24 * 3600)))
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ENABLE_DOCS = os.environ.get("PLANET_ENABLE_DOCS", "1") == "1"
ENABLE_DEMO_SEED = os.environ.get("PLANET_ENABLE_DEMO_SEED", "1") == "1"
ADMIN_INIT_PASSWORD = os.environ.get("PLANET_ADMIN_PASSWORD", "admin123456")
JWT_ISSUER = "inspiration-planet-api"
JWT_AUDIENCE = "inspiration-planet-clients"
ADMIN_TOKEN_TTL_SECONDS = int(os.environ.get("PLANET_ADMIN_TOKEN_TTL", str(12 * 3600)))

# Security & Rate Limiting defaults
DEFAULT_CORS_ORIGINS = [
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:8792",
    "http://localhost:8792",
]
CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("PLANET_CORS_ORIGINS", ",".join(DEFAULT_CORS_ORIGINS)).split(",")
    if origin.strip()
]
RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("PLANET_RATE_WINDOW", "60"))
RATE_LIMIT_DEFAULT_MAX = int(os.environ.get("PLANET_RATE_MAX", "240"))
RATE_LIMIT_AUTH_MAX = int(os.environ.get("PLANET_RATE_AUTH_MAX", "25"))
RATE_LIMIT_UPLOAD_MAX = int(os.environ.get("PLANET_RATE_UPLOAD_MAX", "30"))
LOGIN_MAX_FAILURES = int(os.environ.get("PLANET_LOGIN_MAX_FAILURES", "5"))
LOGIN_LOCKOUT_SECONDS = int(os.environ.get("PLANET_LOGIN_LOCKOUT_SECONDS", "900"))

COLLEGES = [
    "地球科学学院",
    "艺术学院",
    "信息工程学院",
    "管理学院",
    "宝石与材料学院",
]
WORK_TYPES = ["智能体", "网页", "工作流", "Skill", "安卓应用"]
POST_KINDS = ["观点评价", "比赛组队", "经验分享"]

# Enterprise RBAC Permission Catalog
PERMISSIONS_CATALOG = [
    {"code": "dashboard:view", "group": "概览与分析", "label": "查看工作台总览"},
    {"code": "analytics:view", "group": "概览与分析", "label": "查看 BI 数据分析与导出"},
    {"code": "works:view", "group": "业务运营", "label": "查看作品列表与详情"},
    {"code": "works:review", "group": "业务运营", "label": "审核、编辑、精选及下架作品"},
    {"code": "certs:review", "group": "业务运营", "label": "审批学生认证与官方蓝标"},
    {"code": "community:moderate", "group": "业务运营", "label": "治理帖子与评论（置顶/热议/隐藏/删除）"},
    {"code": "announcements:manage", "group": "业务运营", "label": "管理首页公告与轮播配置"},
    {"code": "governance:handle", "group": "客服风控", "label": "处理举报工单与回复平台意见"},
    {"code": "orgs:manage", "group": "组织与权限", "label": "管理高校/院系/企业组织与配额"},
    {"code": "users:manage", "group": "组织与权限", "label": "管理用户账号、角色、认证与禁封"},
    {"code": "rbac:manage", "group": "组织与权限", "label": "配置后台角色与权限矩阵"},
    {"code": "settings:manage", "group": "系统配置", "label": "修改平台参数与功能开关"},
    {"code": "ops:view", "group": "系统运维", "label": "查看系统监控、接口遥测与表状态"},
    {"code": "ops:maintain", "group": "系统运维", "label": "执行数据库热备份、WAL 压缩与运维任务"},
    {"code": "security:view", "group": "安全审计", "label": "查看登录日志、会话与端口安全核查"},
    {"code": "security:manage", "group": "安全审计", "label": "管理 IP 规则、强制踢出与 API Key"},
    {"code": "audit:view", "group": "安全审计", "label": "查看与导出不可变操作审计日志"},
]
ALL_PERMISSION_CODES = [item["code"] for item in PERMISSIONS_CATALOG]

DEFAULT_ADMIN_ROLES = [
    {
        "code": "super_admin",
        "name": "超级管理员",
        "description": "拥有平台全部业务运营、组织权限、系统运维与安全风控控制权。",
        "permissions": ALL_PERMISSION_CODES,
    },
    {
        "code": "content_auditor",
        "name": "内容与认证审核员",
        "description": "负责作品审核、身份认证审批、社区帖子/评论治理及举报处理。",
        "permissions": [
            "dashboard:view",
            "works:view",
            "works:review",
            "certs:review",
            "community:moderate",
            "governance:handle",
            "announcements:manage",
        ],
    },
    {
        "code": "ops_engineer",
        "name": "运维与安全工程师",
        "description": "负责系统监控、接口性能观测、数据库备份维护、定时作业与端口安全核查。",
        "permissions": [
            "dashboard:view",
            "analytics:view",
            "ops:view",
            "ops:maintain",
            "security:view",
            "security:manage",
            "settings:manage",
            "audit:view",
        ],
    },
    {
        "code": "data_analyst",
        "name": "数据分析师（只读）",
        "description": "仅具备看板、BI 分析、作品浏览与运维只读观测权限，无写操作风险。",
        "permissions": [
            "dashboard:view",
            "analytics:view",
            "works:view",
            "ops:view",
            "security:view",
            "audit:view",
        ],
    },
]


def _restrict_secret_file_permissions(secret_file: Path) -> None:
    try:
        if platform.system().lower() == "windows":
            user = os.environ.get("USERNAME", "")
            if user:
                subprocess.run(
                    ["icacls", str(secret_file), "/inheritance:r", "/grant:r", f"{user}:(R,W)"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                    timeout=5,
                )
        else:
            os.chmod(secret_file, 0o600)
    except Exception:
        pass


@lru_cache(maxsize=1)
def get_jwt_secret() -> str:
    env_secret = os.environ.get("PLANET_JWT_SECRET", "").strip()
    if env_secret:
        return env_secret
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    secret_file = DATA_DIR / ".jwt_secret"
    if secret_file.is_file():
        val = secret_file.read_text("utf-8").strip()
        if val:
            _restrict_secret_file_permissions(secret_file)
            return val
    generated = secrets.token_hex(32)
    secret_file.write_text(generated, "utf-8")
    _restrict_secret_file_permissions(secret_file)
    return generated
