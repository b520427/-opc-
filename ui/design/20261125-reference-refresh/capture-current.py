"""Read-only UI audit: isolated browser storage; no build, deploy or real account use."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import hashlib
import json
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DIST = ROOT / "ui/dist/planet"
OUT = HERE / "current"
OUT.mkdir(exist_ok=True)

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(DIST)))
Thread(target=server.serve_forever, daemon=True).start()
origin = f"http://127.0.0.1:{server.server_port}/"
report = {
    "captured_at_utc": datetime.now(timezone.utc).isoformat(),
    "source": str(DIST),
    "index_sha256": hashlib.sha256((DIST / "index.html").read_bytes()).hexdigest(),
    "viewport": {"width": 393, "height": 852},
    "note": "Clean build, isolated storage. No OS status bar or team review toolbar. Static state captures, not business regression.",
    "screens": [], "errors": []
}

def action(page, name, value=None):
    selector = f'button[data-act="{name}"]'
    if value is not None:
        selector += f'[data-id="{value}"]'
    page.locator(selector).filter(visible=True).first.click()
    page.wait_for_timeout(420)

try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        ctx = browser.new_context(viewport=report["viewport"], device_scale_factor=1,
                                  is_mobile=True, has_touch=True, reduced_motion="reduce")
        routes = {
            "home": [],
            "discover": [("tab", "1")],
            "forum": [("tab", "2")],
            "mine": [("tab", "3")],
            "search": [("global-search", None)],
            "filters": [("tab", "1"), ("filters", None)],
            "detail": [("tab", "1"), ("open", "field")],
            "profile": [("tab", "3"), ("profile", None)],
            "inbox": [("inbox", None)],
            "chat": [("inbox", None), ("dm", "lab")],
        }
        for name, steps in routes.items():
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            try:
                page.goto(origin, wait_until="networkidle")
                page.wait_for_function("document.fonts.status==='loaded' && !document.querySelector('.app').inert")
                for act, val in steps:
                    action(page, act, val)
                page.wait_for_timeout(200)
                page.screenshot(path=str(OUT / f"{name}-393.png"))
                metrics = page.evaluate("""() => ({
                  route: document.querySelector('#jz-pocket-062').dataset.page,
                  horizontalOverflow: document.documentElement.scrollWidth > innerWidth,
                  mainScrollHeight: document.querySelector('main').scrollHeight,
                  controls: [...document.querySelectorAll('main input,main textarea,main h1,main h2,.dir-pill,.piece-title,.planet-search,.pr-search-form,.dockbtn')]
                    .filter(el=>el.getBoundingClientRect().width && el.getBoundingClientRect().height)
                    .slice(0,50).map(el=>{
                      const s=getComputedStyle(el),r=el.getBoundingClientRect();
                      return {selector:el.tagName.toLowerCase()+'.'+[...el.classList].join('.'),
                        text:(el.innerText||el.placeholder||'').slice(0,72),
                        font:s.fontFamily,size:s.fontSize,weight:s.fontWeight,lineHeight:s.lineHeight,
                        radius:s.borderRadius,shadow:s.boxShadow,background:s.backgroundColor,
                        rect:{x:r.x,y:r.y,width:r.width,height:r.height}};
                    })
                })""")
                if name in ("search", "profile"):
                    inp = page.locator("main input").filter(visible=True).first
                    if inp.count():
                        inp.focus()
                        page.wait_for_timeout(180)
                        page.screenshot(path=str(OUT / f"{name}-focus-393.png"))
                report["screens"].append({"name": name, "file": f"{name}-393.png", "metrics": metrics, "page_errors": errors})
                print(name + ": captured", flush=True)
            except Exception as exc:
                report["errors"].append({"name": name, "error": str(exc)})
                print(name + ": FAILED " + str(exc)[:160], flush=True)
                page.screenshot(path=str(OUT / f"{name}-failure.png"))
            finally:
                page.close()
        browser.close()
finally:
    server.shutdown()
    (OUT / "capture.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Captured", len(report["screens"]), "states; failures", len(report["errors"]), flush=True)
