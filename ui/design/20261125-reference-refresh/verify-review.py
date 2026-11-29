"""Validate the planning artifact only, not product business flows."""
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect
import json

HERE = Path(__file__).resolve().parent
OUT = HERE / "verification"
OUT.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(HERE)))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/review.html"
report = {"scope": "Design review HTML only; no product changes or business regression", "viewports": [], "errors": []}
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, height in [(1440,1000), (1024,900), (393,852), (320,700)]:
            ctx = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce")
            page = ctx.new_page()
            errors, failed = [], []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("response", lambda r: failed.append({"url":r.url, "status":r.status}) if r.status >= 400 else None)
            page.goto(url, wait_until="networkidle")
            tabs = page.get_by_role("tab")
            topics = []
            for i in range(tabs.count()):
                tab = tabs.nth(i)
                name = tab.inner_text()
                tab.click()
                expect(tab).to_have_attribute("aria-selected", "true")
                page.wait_for_function("Array.from(document.querySelectorAll('.shot-window img')).every(i=>i.complete && i.naturalWidth>0)")
                for group in ["#current-variants", "#reference-variants"]:
                    buttons = page.locator(group + " button")
                    for j in range(buttons.count()):
                        buttons.nth(j).click()
                        page.wait_for_function("Array.from(document.querySelectorAll('.shot-window img')).every(i=>i.complete && i.naturalWidth>0)")
                page.locator("#current-open").click()
                expect(page.locator(".image-dialog")).to_be_visible()
                page.locator("#zoom-toggle").click()
                expect(page.locator(".image-dialog")).to_have_class("image-dialog actual-pixels")
                page.keyboard.press("Escape")
                expect(page.locator(".image-dialog")).not_to_be_visible()
                overflow = page.evaluate("document.documentElement.scrollWidth > innerWidth")
                assert not overflow, f"Horizontal overflow: {width} / {name}"
                topics.append(name)
            tabs.first.click()
            tabs.first.focus()
            # Home / End are shared by both orientations.
            page.keyboard.press("End")
            expect(tabs.last).to_be_focused()
            page.keyboard.press("Home")
            expect(tabs.first).to_be_focused()
            page.screenshot(path=str(OUT / f"review-{width}.png"), full_page=True)
            assert not errors, errors
            assert not failed, failed
            report["viewports"].append({"width":width, "height":height, "topics":topics, "page_errors":errors, "failed_resources":failed, "horizontal_overflow":False, "zoom_escape_keyboard":"passed"})
            ctx.close()
        browser.close()
except Exception as exc:
    report["errors"].append(str(exc))
    raise
finally:
    server.shutdown()
    (OUT / "review-qa.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Review artifact checks passed:", len(report["viewports"]), "viewports")
