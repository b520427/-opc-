"""Local-only Figma export surface; never modifies product source or delivery HTML."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
REPORTS = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        files = {
            "/": ("import.html", "text/html; charset=utf-8"),
            "/import.js": ("import.js", "text/javascript; charset=utf-8"),
            "/app": ("build/灵感星球-首页预览.html", "text/html; charset=utf-8"),
        }
        if path == "/report":
            payload = json.dumps(REPORTS, ensure_ascii=False, indent=2).encode("utf-8")
            content_type = "application/json; charset=utf-8"
        elif path in files:
            name, content_type = files[path]
            payload = (ROOT / name).read_bytes()
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        if urlsplit(self.path).path != "/report":
            self.send_error(404)
            return
        record = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        REPORTS.append(record)
        (ROOT / "runtime-report.json").write_text(
            json.dumps(REPORTS, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Figma import surface: http://127.0.0.1:8792/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8792), Handler).serve_forever()
