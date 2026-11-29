"""Serve the existing self-contained homepage on loopback only."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class PreviewHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] == "/":
            self.path = "/%E7%81%B5%E6%84%9F%E6%98%9F%E7%90%83-%E9%A6%96%E9%A1%B5%E9%A2%84%E8%A7%88.html"
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8791)
    args = parser.parse_args()
    server = ThreadingHTTPServer(
        ("127.0.0.1", args.port), partial(PreviewHandler, directory=str(ROOT))
    )
    print(f"Homepage preview: http://127.0.0.1:{args.port}/", flush=True)
    server.serve_forever()
