"""Configuration for the Inspiration Planet FastAPI backend."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("PLANET_DATA_DIR", str(SERVER_DIR / "data")))
UPLOAD_DIR = Path(os.environ.get("PLANET_UPLOAD_DIR", str(SERVER_DIR / "uploads")))
ADMIN_DIR = REPO_ROOT / "admin"
UI_SRC_DIR = REPO_ROOT / "ui" / "src"
UI_ASSETS_DIR = REPO_ROOT / "ui" / "assets"

DB_PATH = Path(os.environ.get("PLANET_DB_PATH", str(DATA_DIR / "planet.db")))
HOST = os.environ.get("PLANET_HOST", "127.0.0.1")
PORT = int(os.environ.get("PLANET_PORT", "8000"))
TOKEN_TTL_SECONDS = int(os.environ.get("PLANET_TOKEN_TTL", str(7 * 24 * 3600)))
MAX_UPLOAD_BYTES = 5 * 1024 * 1024

COLLEGES = [
    "地球科学学院",
    "艺术学院",
    "信息工程学院",
    "管理学院",
    "宝石与材料学院",
]
WORK_TYPES = ["智能体", "网页", "工作流", "Skill", "安卓应用"]
POST_KINDS = ["观点评价", "比赛组队", "经验分享"]


def get_jwt_secret() -> str:
    env_secret = os.environ.get("PLANET_JWT_SECRET", "").strip()
    if env_secret:
        return env_secret
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    secret_file = DATA_DIR / ".jwt_secret"
    if secret_file.is_file():
        val = secret_file.read_text("utf-8").strip()
        if val:
            return val
    generated = secrets.token_hex(32)
    secret_file.write_text(generated, "utf-8")
    return generated
