"""Exercise the released search UI in Chrome, including Chromium IME editing."""
import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
VIEWPORT = {"width": 438, "height": 533}


def verify(html, output):
    output.mkdir(parents=True, exist_ok=True)
    errors, network, layouts, screens = [], [], [], {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        page = browser.new_page(viewport=VIEWPORT, reduced_motion="reduce")
        page.set_default_timeout(5000)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: network.append(request.url)
                if request.url.startswith(("https:", "http:")) else None)
        page.goto(html.resolve().as_uri())
        main = page.locator("main")
        field = page.get_by_role("searchbox", name="搜索作品")
        form = page.get_by_role("search", name="作品搜索")
        clear = form.get_by_role("button", name="清除搜索词")
        submit = form.get_by_role("button", name="搜索", exact=True)
        matches = main.locator(".pr-match")
        filters = main.get_by_role("button", name="筛选", exact=True)
        route = page.locator(".planet-app")

        def capture(name):
            page.evaluate("document.fonts.ready")
            main.evaluate("n=>Promise.all([...n.querySelectorAll('img')].filter(i=>i.loading!=='lazy'||i.getBoundingClientRect().top<innerHeight).map(i=>i.decode()))")
            file = output / f"{name}.png"
            page.screenshot(path=file, animations="disabled")
            screens[name] = {"file": file.name, "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}

        page.keyboard.press("Control+k")
        expect(field).to_be_focused()
        expect(clear).to_be_hidden()
        assert field.evaluate("n => getComputedStyle(n).outlineStyle") == "none"
        assert form.evaluate("n => parseInt(getComputedStyle(n).outlineWidth)") >= 2
        capture("focus-438")
        initial_box = form.bounding_box()

        # Chrome's native composition path dispatches real beforeinput and composition events.
        cdp = page.context.new_cdp_session(page)
        cdp.send("Input.imeSetComposition", {"text": "石迹", "selectionStart": 2, "selectionEnd": 2})
        expect(field).to_have_value("石迹")
        field.press("Enter")
        expect(main.locator(".search-results")).to_have_count(0)
        expect(field).to_be_focused()
        field.press("Escape")
        expect(route).to_have_attribute("data-page", "search")
        cdp.send("Input.imeSetComposition", {"text": "石迹", "selectionStart": 2, "selectionEnd": 2})
        cdp.send("Input.insertText", {"text": "石迹"})
        expect(field).to_have_value("石迹")
        expect(clear).to_be_visible()
        capture("text-438")
        field.press("Home")
        field.press("ArrowRight")
        field.press("Enter")
        expect(matches).to_have_count(1)
        expect(matches.first).to_contain_text("石迹手记")
        expect(matches.first.locator('mark').first).to_have_text('石迹')
        result_box = form.bounding_box()
        assert all(abs(initial_box[k]-result_box[k]) <= 1 for k in ('x','y','width','height')),(initial_box,result_box)
        expect(field).to_be_focused()
        assert field.evaluate("n=>[n.selectionStart,n.selectionEnd]") == [1, 1]
        capture("results-438")

        for width in (320, 360, 390, 438, 480):
            page.set_viewport_size({**VIEWPORT, "width": width})
            layout = form.evaluate("""f => {
                const box = n => {const r=n.getBoundingClientRect();return [r.x,r.width,r.height]};
                return {frame:box(f), input:box(f.elements.q),
                        clear:box(f.querySelector('[data-act=clear-query]')),
                        submit:box(f.querySelector('[type=submit]'))};
            }""")
            left, size, _ = layout["frame"]
            assert 0 <= left and left + size <= width + 1, (width, layout)
            previous = left
            for key in ("input", "clear", "submit"):
                x, w, h = layout[key]
                assert x >= previous - 1 and w >= 44 and h >= 44, (width, key, layout)
                previous = x + w
            assert previous <= left + size
            assert main.evaluate("n=>n.scrollWidth<=n.clientWidth+1")
            layouts.append({"viewport": width, **layout})
            if width == 320:
                capture("results-320")
        page.set_viewport_size(VIEWPORT)

        field.fill("未提交的草稿")
        filters.click()
        college = page.locator("[data-choice=college]").get_by_role("radio", name="艺术学院")
        college.click()
        page.locator("[data-act=cancel-filters]").click()
        expect(field).to_have_value("未提交的草稿")
        expect(filters).to_be_focused()
        expect(matches).to_have_count(1)
        filters.click()
        college.click()
        page.locator("#jz-apply").click()
        expect(filters).to_be_focused()
        expect(field).to_have_value("未提交的草稿")
        expect(main.locator(".pr-empty")).to_be_visible()
        clear.click()
        expect(field).to_have_value("")
        expect(field).to_be_focused()
        expect(main.locator(".filter-summary")).to_have_text("艺术学院")
        expect(matches).to_have_count(2)

        field.fill("没有这个作品名称")
        field.press("Tab")
        expect(clear).to_be_focused()
        page.keyboard.press("Tab")
        expect(submit).to_be_focused()
        page.keyboard.press("Enter")
        expect(main.get_by_role("heading", name="没有找到匹配的作品")).to_be_focused()
        expect(field).to_have_value("没有这个作品名称")
        main.get_by_role("button", name="重新搜索").click()
        expect(field).to_be_focused()
        term = main.get_by_role("button", name="石迹", exact=True)
        expect(term).to_have_count(1)
        term.click()
        expect(main.locator("[data-search-outcome]")).to_be_focused()
        matches.first.click()
        expect(route).to_have_attribute("data-page", "detail")
        main.get_by_role("button", name="返回", exact=True).click()
        expect(matches.first).to_be_focused()
        expect(field).to_have_value("石迹")
        field.press("Escape")
        expect(field).to_have_value("")
        expect(field).to_be_focused()
        field.press("Escape")
        expect(route).to_have_attribute("data-page", "home")
        assert not errors and not network, (errors, network)
        browser_version = browser.version
        browser.close()

    report = {
        "html_sha256": hashlib.sha256(html.read_bytes()).hexdigest(),
        "chrome": browser_version,
        "checks": ["keyboard shortcut", "focused capsule", "IME preedit, enter, escape and commit",
                   "submitted result and caret", "cancel/apply filters with draft", "clear with filters",
                   "keyboard submit and no results", "history and detail return", "two-stage escape"],
        "layouts": layouts, "input_bounds_before_submit": initial_box, "input_bounds_after_submit": result_box,
        "screens": screens, "errors": errors, "external_requests": network,
    }
    (output / "search.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PASS search, keyboard, IME, filters and {len(layouts)} widths. {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, default=ROOT / "灵感星球-首页预览.html")
    parser.add_argument("--output", type=Path, default=ROOT / "ui/previews/planet-search")
    args = parser.parse_args()
    verify(args.html, args.output)
