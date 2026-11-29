"""Verify readable mobile layout, real routes and local demo interactions."""
import json
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "ui/previews/planet-home"


def wait_for_settled_frame(page):
    page.evaluate("document.fonts.ready")
    page.wait_for_function("""() => !document.querySelector(
        '.planet-loader, #jz-pocket-062 [aria-busy="true"], #jz-pocket-062 .app[inert]'
    )""")
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")


def verify():
    OUT.mkdir(parents=True, exist_ok=True)
    checks = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="chrome", args=["--no-proxy-server"], headless=True
        )
        page = browser.new_page(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            reduced_motion="reduce",
        )
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def act(name, ident=None):
            selector = f'button[data-act="{name}"]'
            if ident is not None:
                selector += f'[data-id="{ident}"]'
            page.locator(selector + ":visible").first.click()

        def route(name):
            expect(page.locator("#jz-pocket-062")).to_have_attribute("data-page", name)

        def snap(filename):
            wait_for_settled_frame(page)
            page.screenshot(path=OUT / filename, animations="disabled")

        page.goto((ROOT / "灵感星球-首页预览.html").as_uri())
        route("home")
        expect(page.locator(".planet-feature")).to_be_visible()
        expect(page.locator(".dockbtn")).to_have_count(5)
        expect(page.locator(".planet-discussion")).to_be_attached()
        snap("home-390.png")
        checks.append("390×844 home has featured work, discussion and five navigation actions")

        expect(page.locator(".planet-archive")).to_have_count(0)
        card = page.locator(".r6-feed .planet-small-card").last
        expected_title = card.locator("strong").inner_text()
        card.scroll_into_view_if_needed()
        main = page.locator("main")
        saved_scroll = main.evaluate("el => el.scrollTop")
        card.click()
        route("detail")
        expect(page.locator(".detailtitle h2")).to_have_text(expected_title)
        act("back")
        route("home")
        expect(page.locator(".planet-archive")).to_have_count(0)
        assert abs(main.evaluate("el => el.scrollTop") - saved_scroll) <= 2, "return lost work-list position"
        checks.append("Removed last-week module; final recommended work opens correctly and Back restores scroll position")

        act("home-mode", "new")
        expect(page.locator(".release-line")).to_have_count(9)
        act("home-mode", "rank")
        expect(page.locator(".board-list .projectrow")).to_have_count(9)
        act("home-days", "30")
        act("home-rank", "rise")
        expect(page.locator(".board-list .projectrow")).to_have_count(4)
        act("home-mode", "hot")
        checks.append("Recommended/latest/ranking, period and rising controls")

        act("tab", "1")
        act("global-search")
        route("search")
        expect(page.get_by_text("历史搜索", exact=True)).to_be_visible()
        page.locator('main [name="q"]').fill("校园智能助手")
        page.locator('form[data-form="search"] [type="submit"]').click()
        expect(page.locator(".search-results .projectrow")).to_have_count(1)
        act("open", "campus-ai")
        route("detail")
        expect(page.locator(".detailtitle h2")).to_have_text("校园智能助手")
        act("experience", "campus-ai")
        route("experience")
        page.locator('form[data-form="trial"] [type="submit"]').click()
        expect(page.locator(".demoout")).to_contain_text("非实时教务数据")
        checks.append("Search -> matching work -> same detail/cover -> local trial output")

        act("tab", "0")
        act("filters")
        expect(page.locator("#jz-filters")).to_be_visible()
        act("cancel-filters")
        route("home")
        act("filters")
        choice = page.locator('[data-choice="type"]')
        if choice.locator(".choice-head").get_attribute("aria-expanded") != "true":
            choice.locator(".choice-head").click()
        choice.get_by_role("radio", name="智能体", exact=True).click()
        page.locator('form[data-form="filters"] [type="submit"]').click()
        route("discover")
        expect(page.locator(".plaza-grid .piece")).to_have_count(2)
        act("tab", "0")
        checks.append("Home filter cancel preserves home; apply opens filtered directory")

        from compose_path import choose_work
        choose_work(page)
        route("publish")
        act("back")
        route("home")
        page.locator('.planet-discussion > button[data-act="showcase-forum"]').click()
        route("forum")
        act("tab", "0")
        act("inbox")
        route("inbox")
        act("tab", "3")
        route("mine")
        act("tab", "0")
        route("inbox")
        act("tab", "0")
        route("home")
        act("home-mode", "hot")
        expect(page.locator(".planet-feature")).to_be_visible()
        checks.append(
            "Publish/back, community, inbox and personal navigation; "
            "tab restores its route and tapping active home resets to home"
        )

        layouts = []
        for width, height in [(390, 844), (430, 932), (320, 568), (1440, 900)]:
            page.set_viewport_size({"width": width, "height": height})
            expect(page.locator(".planet-feature-copy > p")).to_be_attached()
            page.locator("main").evaluate("(el)=>el.scrollTop=0")
            metrics = page.evaluate("""() => {
              const main = document.querySelector('main');
              const root = document.querySelector('#jz-pocket-062');
              const box = (el) => {
                const r = el.getBoundingClientRect();
                return {x:r.x, y:r.y, width:r.width, height:r.height, bottom:r.bottom};
              };
              const controls = [
                '.planet-notification', '.planet-search',
                '.planet-hero .planet-cta', '.planet-tab', '.planet-filter',
                '.planet-feature-bottom .planet-cta',
                '.planet-discussion > button', '.dockbtn'
              ].flatMap(selector => [...document.querySelectorAll(selector)].map(el => ({
                label: el.getAttribute('aria-label') || el.textContent.trim(),
                selector, ...box(el)
              })));
              return {
                mainWidth:main.clientWidth, mainScrollWidth:main.scrollWidth,
                rootWidth:root.clientWidth, documentWidth:document.documentElement.clientWidth,
                documentScrollWidth:document.documentElement.scrollWidth,
                mainHeight:main.clientHeight, mainScrollHeight:main.scrollHeight,
                bodyFont:parseFloat(getComputedStyle(document.querySelector('.planet-feature-copy > p')).fontSize),
                heroFont:parseFloat(getComputedStyle(document.querySelector('.planet-hero h2')).fontSize),
                dock:box(document.querySelector('.dock')), controls
              };
            }""")
            assert metrics["mainScrollWidth"] <= metrics["mainWidth"] + 1, (
                f"main horizontal overflow at {width}×{height}: {metrics}"
            )
            assert metrics["documentScrollWidth"] <= metrics["documentWidth"] + 1, (
                f"document horizontal overflow at {width}×{height}: {metrics}"
            )
            assert metrics["rootWidth"] <= 480, f"desktop phone layout too wide: {metrics}"
            assert metrics["bodyFont"] >= 13, f"body text too small at {width}: {metrics}"
            assert metrics["heroFont"] >= 26, f"hero title too small at {width}: {metrics}"
            small = [control for control in metrics["controls"] if
                     control["height"] < 43.5 or control["width"] < 43.5]
            assert not small, f"primary target smaller than 44px at {width}: {small}"
            if width == 320:
                assert metrics["mainScrollHeight"] > metrics["mainHeight"], "small phone must scroll"
            expect(page.locator(".dock")).to_be_in_viewport()
            assert metrics["dock"]["bottom"] <= height + 1, (
                f"navigation outside viewport at {width}×{height}: {metrics['dock']}"
            )
            snap(f"home-{width}x{height}.png")
            page.locator("main").evaluate("(el)=>el.scrollTop=el.scrollHeight")
            assert page.locator("main").evaluate("m=>Math.abs(m.scrollTop - (m.scrollHeight - m.clientHeight))<2")
            expect(card).to_be_in_viewport(ratio=0.99)
            tail = card.bounding_box()
            content = main.bounding_box()
            dock = page.locator(".dock").bounding_box()
            assert (tail["y"] >= content["y"] - 1 and tail["y"] + tail["height"]
                    <= min(content["y"] + content["height"], dock["y"]) + 1), (
                f"last recommended work clipped or hidden behind navigation at {width}×{height}: {tail}"
            )
            snap(f"home-{width}x{height}-bottom.png")
            page.locator('.planet-discussion > button[data-act="showcase-forum"]').click(trial=True)
            layouts.append({"viewport": {"width": width, "height": height}, **metrics})
        checks.append(
            "390×844 / 430×932 / 320×568 / 1440×900: readable text, 44px primary targets, "
            "normal scrolling, no horizontal overflow, final content clear of navigation"
        )
        assert not errors, errors
        report = {
            "status": "passed",
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "checks": checks, "layouts": layouts, "page_errors": errors,
        }
        (OUT / "verification.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        browser.close()


if __name__ == "__main__":
    try:
        verify()
    except Exception as error:
        (OUT / "verification.json").write_text(
            json.dumps({
                "status": "failed",
                "checked_at": datetime.now(timezone.utc).isoformat(),
                "error": str(error),
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        raise
