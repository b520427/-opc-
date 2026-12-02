"""Run the Inspiration Planet FastAPI backend + Admin Console locally."""
from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import uvicorn
from server import config

if __name__ == "__main__":
    print(f"Inspiration Planet API:   http://{config.HOST}:{config.PORT}/docs")
    print(f"Inspiration Planet Admin: http://{config.HOST}:{config.PORT}/admin")
    uvicorn.run("server.main:app", host=config.HOST, port=config.PORT, reload=False)
