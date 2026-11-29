"""Focused runtime regression for the two homepage browser annotations."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "ui/previews/home-announcement-carousel-20261128"
URL = "http://127.0.0.1:8792/app"


def settle(page):
    page.evaluate("document.fonts.ready")
    page.wait_for_function("() => !document.querySelector('.planet-loader,.app[inert]')")
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    checks, errors = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-proxy-server"])
        page = browser.new_page(viewport={"width": 473, "height": 685}, reduced_motion="reduce")
        page.set_default_timeout(8000)
        page.on("pageerror", lambda error: errors.append(str(error)))

        def route(name):
            expect(page.locator("#jz-pocket-062")).to_have_attribute("data-page", name)

        def act(name, ident=None):
            selector = f'button[data-act="{name}"]'
            if ident is not None:
                selector += f'[data-id="{ident}"]'
            page.locator(selector + ":visible").first.click()

        def select(index):
            page.locator(f'[data-announcement-page="{index}"]').click()
            expect(page.locator(".planet-announcements")).to_have_attribute("data-index", str(index))

        def current_cta():
            return page.locator(".planet-announcement-slide:not([inert]) .planet-cta")

        page.goto(URL)
        settle(page)
        route("home")
        host = page.locator(".planet-announcements")
        expect(host).to_have_attribute("data-rotation", "paused")
        expect(page.locator(".planet-home .planet-search")).to_have_count(0)
        expect(page.locator(".planet-archive")).to_have_count(0)
        expect(page.locator(".planet-announcement-slide")).to_have_count(3)
        expect(page.locator(".planet-announcement-slide[inert][aria-hidden=true]")).to_have_count(2)
        page.evaluate("""() => {
            window.savedAnnouncement=document.querySelector('.planet-announcements');
            window.savedDiscussion=document.querySelector('.planet-discussion');
        }""")
        for mode, title in [("new", "最新校园作品"), ("rank", "校园试用排行榜"), ("hot", "")]:
            act("home-mode", mode)
            if title:
                expect(page.locator(".planet-home-results h2").first).to_have_text(title)
            assert page.evaluate("""() => savedAnnouncement===document.querySelector('.planet-announcements')
                && savedDiscussion===document.querySelector('.planet-discussion')""")
            expect(page.locator(".planet-discussion")).to_have_count(1)
            expect(page.locator(".planet-archive")).to_have_count(0)
        page.locator('[data-act="home-mode"][data-id="hot"]').press("ArrowRight")
        expect(page.locator('[data-act="home-mode"][data-id="new"]')).to_be_focused()
        page.locator('[data-act="home-mode"][data-id="new"]').press("Home")
        expect(page.locator('[data-act="home-mode"][data-id="hot"]')).to_be_focused()
        checks.append("Top mode controls update only results and preserve announcement/discussion nodes; mode keyboard works")

        for i in range(3):
            select(i)
            expect(page.locator(".planet-announcement-slide:not([inert])")).to_have_attribute("id", f"planet-announcement-{i}")
            expect(page.locator(".planet-announcement-status")).to_contain_text(f"第 {i+1} 条")
        page.locator('[data-announcement-page="2"]').press("ArrowRight")
        expect(page.locator('[data-announcement-page="0"]')).to_be_focused()
        page.locator('[data-announcement-page="0"]').press("End")
        expect(host).to_have_attribute("data-index", "2")
        checks.append("Announcement pages, manual live status, wrapping arrows/Home/End, inactive slides inert")

        select(0)
        current_cta().click()
        route("discover")
        act("global-search")
        route("search")
        expect(page.locator('main [name="q"]')).to_be_visible()
        act("back")
        route("discover")
        act("tab", "0")
        route("home")
        select(1)
        current_cta().click()
        expect(page.locator("#planet-compose-sheet")).to_be_visible()
        page.locator(".planet-compose-cancel").click()
        expect(current_cta()).to_be_focused()
        select(2)
        current_cta().click()
        route("forum")
        act("tab", "0")
        route("home")
        act("filters")
        expect(page.locator("#jz-filters")).to_be_visible()
        act("cancel-filters")
        act("inbox")
        route("inbox")
        act("back")
        route("home")
        page.locator('.planet-discussion [data-act="home-discussion"]').click()
        route("thread")
        act("back")
        route("home")
        checks.append("All three announcement CTAs, compose return focus, plaza search, filters, inbox, discussion route work")

        # Explicit start must work even while focus and hover stay on the play button.
        page.emulate_media(reduced_motion="no-preference")
        select(0)
        play = page.locator('[data-announcement-rotation]')
        play.click()
        expect(play).to_be_focused()
        expect(host).to_have_attribute("data-running", "true")
        expect(host).to_have_attribute("data-index", "1", timeout=7800)
        expect(play).to_be_focused()
        current_cta().click()
        expect(page.locator("#planet-compose-sheet")).to_be_visible()
        expect(host).to_have_attribute("data-rotation", "paused")
        page.wait_for_timeout(6250)
        expect(host).to_have_attribute("data-index", "1")
        page.locator(".planet-compose-cancel").click()
        expect(current_cta()).to_be_focused()
        checks.append("Explicit play advances after real 6-second interval without moving focus; open compose stays on same slide for >6 seconds and restores CTA focus")

        # User pauses remain paused beyond one full interval.
        play.click()
        expect(host).to_have_attribute("data-running", "true")
        play.click()
        page.mouse.move(470, 600)
        act("home-mode", "hot")
        page.wait_for_timeout(6250)
        expect(host).to_have_attribute("data-index", "1")
        expect(host).to_have_attribute("data-running", "false")

        # Entering content with keyboard, hover, leaving the viewport and preference changes stop playback.
        play.click()
        current_cta().focus()
        expect(host).to_have_attribute("data-running", "false")
        page.locator('[data-act="home-mode"][data-id="hot"]').focus()
        page.mouse.move(470, 600)
        expect(host).to_have_attribute("data-running", "true")
        page.locator(".planet-announcement-viewport").hover()
        expect(host).to_have_attribute("data-running", "false")
        page.mouse.move(470, 600)
        expect(host).to_have_attribute("data-running", "true")
        page.locator("main").evaluate("el => el.scrollTop=el.scrollHeight")
        expect(host).to_have_attribute("data-running", "false")
        page.locator("main").evaluate("el => el.scrollTop=0")
        expect(host).to_have_attribute("data-running", "true")
        page.emulate_media(reduced_motion="reduce")
        expect(host).to_have_attribute("data-rotation", "paused")
        expect(host).to_have_attribute("data-running", "false")
        checks.append("Pause persists >6 seconds; focus, hover, offscreen and reduced-motion stop playback")

        # Detach the old home while actively playing, then ensure it never updates again.
        page.emulate_media(reduced_motion="no-preference")
        play.click()
        page.evaluate("window.detachedAnnouncement=document.querySelector('.planet-announcements')")
        detached_index = host.get_attribute("data-index")
        act("tab", "1")
        route("discover")
        page.wait_for_timeout(6250)
        assert page.evaluate("detachedAnnouncement.dataset.index") == detached_index
        act("tab", "0")
        route("home")
        page.emulate_media(reduced_motion="reduce")
        checks.append("Route away unmounts timer/listeners; detached announcement does not change after >6 seconds")

        # Real Chromium touch events, not a synthetic call to the carousel implementation.
        touch_context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, reduced_motion="reduce")
        touch = touch_context.new_page()
        touch.on("pageerror", lambda error: errors.append(str(error)))
        touch.goto(URL)
        settle(touch)
        cdp = touch_context.new_cdp_session(touch)
        viewport = touch.locator(".planet-announcement-viewport").bounding_box()
        y = viewport["y"] + 64
        cdp.send("Input.dispatchTouchEvent", {"type":"touchStart", "touchPoints":[{"x":310,"y":y}]})
        for x in (280, 240, 195, 135):
            cdp.send("Input.dispatchTouchEvent", {"type":"touchMove", "touchPoints":[{"x":x,"y":y}]})
            touch.wait_for_timeout(25)
        cdp.send("Input.dispatchTouchEvent", {"type":"touchEnd", "touchPoints":[]})
        expect(touch.locator(".planet-announcements")).to_have_attribute("data-index", "1")
        touch.locator(".planet-announcement-slide:not([inert]) .planet-cta").tap()
        expect(touch.locator("#planet-compose-sheet")).to_be_visible()
        touch.locator(".planet-compose-cancel").tap()
        touch.screenshot(path=OUT / "touch-after-swipe.png", animations="disabled")
        checks.append("Native touch swipe advances slide; immediate next intentional CTA tap is not swallowed")

        assert not errors, errors
        browser.close()
    report = {"url": URL, "checks": checks, "page_errors": errors, "result": "PASS"}
    (OUT / "interaction-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run()
