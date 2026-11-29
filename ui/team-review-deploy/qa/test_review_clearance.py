"""Check that the review toolbar leaves real application controls reachable.

Use REVIEW_TEAM_URL for the guided invitation and NOV25_APP_URL for the site.
An optional --adapter serves the proposed review adapter in this isolated
browser only. This check creates no reviewer, comment or shared application data.
"""
import argparse
import os
import re
import sys
import traceback
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from test_team_review import harness, origin, press, tool


def center_is_reachable(locator):
    return locator.evaluate("""element => {
        const r = element.getBoundingClientRect();
        let hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
        while (hit?.shadowRoot) {
            const inner = hit.shadowRoot.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
            if (!inner || inner === hit) break;
            hit = inner;
        }
        return Boolean(hit && element.contains(hit));
    }""")


def app_stays_in_viewport(page, mobile):
    if not mobile:
        return
    layout = page.locator("#jz-pocket-062").evaluate("""app => {
      const r=app.getBoundingClientRect();
      return {top:r.top,bottom:r.bottom,height:innerHeight,scroll:scrollY};
    }""")
    assert layout["scroll"] == 0, f"Review spacing created document scrolling: {layout}"
    assert layout["top"] >= 63 and layout["bottom"] <= layout["height"] + 1, \
        f"Application escaped the reserved review viewport: {layout}"


def check_publish_and_markers(page, mobile):
    """Existing markers must not capture normal product taps."""
    root = harness(page)
    expect(root.locator(".rv-pin:visible")).to_have_count(0)
    publish = page.locator("#jz-pocket-062 [data-act=compose-menu]")
    publish.scroll_into_view_if_needed()
    assert center_is_reachable(publish), "Publish center is obstructed by an existing review marker"
    press(tool(page, "review"), mobile)
    expect(root.get_by_test_id("review-list")).to_be_visible()
    if root.locator(".rv-pin").count():
        expect(root.locator(".rv-pin").first).to_be_visible()
    press(root.locator(".rv-list .rv-head .x"), mobile)
    expect(root.get_by_test_id("review-list")).to_be_hidden()
    expect(root.locator(".rv-pin:visible")).to_have_count(0)
    assert center_is_reachable(publish), "Closing the review list left a marker over publish"
    press(publish, mobile)
    dialog = page.locator("#planet-compose-sheet")
    expect(dialog).to_be_visible()
    assert center_is_reachable(dialog.get_by_role("button", name="发布作品", exact=True))
    press(dialog.get_by_role("button", name="关闭发布菜单"), mobile)
    expect(dialog).to_be_hidden()
    app_stays_in_viewport(page, mobile)


def verify(adapter, screens):
    invite = os.environ["REVIEW_TEAM_URL"]
    app_url = os.environ["NOV25_APP_URL"]
    if urlsplit(invite).path != "/team/join":
        raise ValueError("The guided team invitation is required")
    screens.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for width, height in ((320, 425), (441, 544), (588, 693), (412, 839), (1366, 880)):
                mobile = width < 1000
                print(f"RUN clearance {width}x{height}", flush=True)
                context = browser.new_context(viewport={"width": width, "height": height},
                                              has_touch=mobile, is_mobile=mobile,
                                              locale="zh-CN", reduced_motion="reduce")
                page = context.new_page()
                page.set_default_timeout(10000)
                page.goto(invite, wait_until="domcontentloaded")
                assert origin(page.url) == origin(app_url)
                if adapter:
                    # Discover the deployed script from the authenticated entry.
                    entry = context.request.get(app_url).text()
                    source = re.search(r'<script defer src="([^"]+)" data-team-review-modal', entry)
                    assert source, "Review adapter is missing from the current entry"
                    page.route("**/" + source[1], lambda route: route.fulfill(
                        path=str(adapter), content_type="application/javascript"))
                page.goto(app_url, wait_until="domcontentloaded")
                app = page.locator("#jz-pocket-062")
                expect(app).to_have_attribute("data-page", "home")
                expect(tool(page, "review")).to_be_visible()
                app_stays_in_viewport(page, mobile)
                if mobile:
                    page.evaluate("window.scrollTo({top:99999,behavior:'instant'})")
                    app_stays_in_viewport(page, mobile)
                check_publish_and_markers(page, mobile)
                for index, route_name in (("1", "discover"), ("2", "forum"), ("3", "mine"), ("0", "home")):
                    button = app.locator(f'.dockbtn[data-act=tab][data-id="{index}"]')
                    assert center_is_reachable(button), f"Dock {index} is obstructed"
                    press(button, mobile)
                    expect(app).to_have_attribute("data-page", route_name)
                    app_stays_in_viewport(page, mobile)
                press(app.locator('main button[data-act=inbox]:visible').first, mobile)
                press(app.locator('main button[data-act=dm]:visible').first, mobile)
                expect(app).to_have_attribute("data-page", "chat")
                form = app.locator('form[data-form=message]')
                field = form.locator("[name=text]")
                field.fill("评审工具栏触点检查")
                send = form.locator('button[type=submit]')
                assert center_is_reachable(send), "Composer send is obstructed"
                press(send, mobile)
                expect(app.locator(".ac-turn.out").last).to_contain_text("评审工具栏触点检查")
                app_stays_in_viewport(page, mobile)
                for action in ("pick", "review"):
                    assert center_is_reachable(tool(page, action)), f"Review {action} is obstructed"
                press(tool(page, "review"), mobile)
                expect(harness(page).get_by_test_id("review-list")).to_be_visible()
                press(harness(page).locator(".rv-list .rv-head .x"), mobile)
                expect(harness(page).get_by_test_id("review-list")).to_be_hidden()
                page.screenshot(path=screens / f"clearance-{width}.png", animations="disabled")
                context.close()
                print(f"PASS clearance {width}x{height}", flush=True)
        finally:
            if sys.exc_info()[0] and "page" in locals():
                try:
                    print("Failed route:", page.locator("#jz-pocket-062").get_attribute("data-page"), flush=True)
                    page.screenshot(path=screens / "failed-clearance.png")
                except Exception:
                    print("Failure screenshot unavailable", flush=True)
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--screens", type=Path, required=True)
    args = parser.parse_args()
    try:
        verify(args.adapter.resolve(strict=True) if args.adapter else None, args.screens)
    except Exception as error:
        # Avoid Playwright navigation tracebacks that include invitation tokens.
        frames = [f"{f.name}:{f.lineno}" for f in traceback.extract_tb(error.__traceback__)
                  if Path(f.filename).resolve() == Path(__file__).resolve()]
        print("FAIL review clearance:", type(error).__name__, " > ".join(frames), file=sys.stderr)
        sys.exit(1)
