"""Exercise the dock chooser and locally publish one work and one forum article."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[2]


def verify_handle(page, dialog, main, motion, output, size):
    width, height = size
    dialog.evaluate("el => Promise.all(el.getAnimations().map(animation => animation.finished))")
    head = dialog.locator("header").bounding_box()
    x, y = head["x"] + head["width"] / 2, head["y"] + 10
    origin = dialog.bounding_box()["y"]
    content = main.bounding_box()
    cdp = page.context.new_cdp_session(page)

    def touch(kind, dx=0, dy=0):
        points = [{"x": x + dx, "y": y + dy, "id": 1}] if kind in ("touchStart", "touchMove") else []
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

    def travel():
        return round(dialog.bounding_box()["y"] - origin, 2)

    touch("touchStart")
    touch("touchMove", dy=12)
    touch("touchMove", dy=36)
    held = travel()
    assert held == 0 if motion == "reduce" else 15 < held < 36, held
    assert main.bounding_box() == content
    if output and motion != "reduce":
        page.screenshot(path=str(output / f"compose-{width}x{height}-drag.png"))
    touch("touchEnd")
    samples = dialog.evaluate("""el => new Promise(resolve => {
        const start = performance.now(), rows = [];
        function measure(now) {
            rows.push(el.getBoundingClientRect().top);
            if (now - start >= 230) resolve(rows);
            else requestAnimationFrame(measure);
        }
        requestAnimationFrame(measure);
    })""")
    offsets = [round(value - origin, 2) for value in samples]
    assert abs(offsets[-1]) <= 0.2
    if motion != "reduce":
        assert any(1 < sample < held - 1 for sample in offsets), offsets
    expect(dialog).to_be_visible()
    if output and motion != "reduce":
        page.screenshot(path=str(output / f"compose-{width}x{height}-returned.png"))
    touch("touchStart")
    touch("touchMove", dx=48, dy=3)
    touch("touchMove", dx=56, dy=90)
    assert travel() == 0
    touch("touchEnd")
    expect(dialog).to_be_visible()
    touch("touchStart")
    touch("touchMove", dy=82)
    touch("touchCancel")
    expect(dialog).to_be_visible()
    dialog.evaluate("el => Promise.all(el.getAnimations().map(animation => animation.finished))")
    assert travel() == 0
    touch("touchStart")
    touch("touchMove", dy=80)
    touch("touchEnd")
    expect(dialog).to_be_hidden()
    cdp.detach()
    return {"draggedFingerPx": 36, "sheetTravelPx": held, "releaseSamplesPx": offsets}


def verify(browser, url, output, size, motion):
    width, height = size
    context = browser.new_context(viewport={"width": width, "height": height},
                                  is_mobile=True, has_touch=True, reduced_motion=motion)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(6000)
    page.goto(url)
    app = page.locator("#jz-pocket-062")
    main = app.locator("main")
    menu = app.locator('button[data-act="compose-menu"]')
    dialog = page.get_by_role("dialog", name="发布", exact=True)
    title = dialog.get_by_role("heading", name="发布", exact=True)
    work = dialog.get_by_role("button", name="发布作品")
    article = dialog.get_by_role("button", name="写文章")
    cancel = dialog.get_by_role("button", name="关闭发布菜单")
    assert menu.inner_text().strip() == ""
    expect(menu).to_have_attribute("aria-haspopup", "dialog")
    menu.tap()
    expect(title).to_be_focused()
    expect(menu).to_have_attribute("aria-expanded", "true")
    dialog.evaluate("el => Promise.all(el.getAnimations().map(animation => animation.finished))")
    bounds = dialog.bounding_box()
    assert bounds and bounds["y"] > 0 and abs(bounds["y"] + bounds["height"] - height) <= 1, bounds
    assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    page.evaluate("document.fonts.ready")
    expect(dialog.locator("img.planet-compose-art")).to_have_count(2)
    dialog.evaluate("el => Promise.all([...el.querySelectorAll('img')].map(img => img.decode()))")
    if motion == "reduce":
        assert dialog.evaluate("el => getComputedStyle(el).animationName === 'none'")
    if output:
        page.screenshot(path=str(output / f"compose-{width}x{height}.png"), animations="disabled")
    if width == 320:
        cdp = context.new_cdp_session(page)
        cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"bottom": 34, "left": 24, "right": 22}})
        for prop, value in [("padding-bottom", "34px"), ("padding-left", "24px"), ("padding-right", "22px")]:
            expect(dialog).to_have_css(prop, value)
        assert dialog.evaluate("el => el.scrollHeight === el.clientHeight && el.scrollWidth === el.clientWidth")
        cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {}})
        cdp.detach()
    page.keyboard.press("Shift+Tab")
    expect(article).to_be_focused()
    page.keyboard.press("Tab")
    expect(cancel).to_be_focused()
    page.keyboard.press("Tab")
    expect(work).to_be_focused()
    page.keyboard.press("Escape")
    expect(dialog).to_be_hidden()
    expect(menu).to_be_focused()
    expect(menu).to_have_attribute("aria-expanded", "false")

    # Backdrop dismissal must end on the backdrop. A release after a drag
    # out of the sheet should leave its actions available.
    menu.click()
    rect = dialog.bounding_box()
    page.mouse.move(rect["x"] + 20, rect["y"] + 6)
    page.mouse.down()
    page.mouse.move(8, 3)
    page.mouse.up()
    expect(dialog).to_be_visible()
    page.touchscreen.tap(8, 3)
    expect(dialog).to_be_hidden()
    expect(menu).to_be_focused()
    menu.click()
    gesture = verify_handle(page, dialog, main, motion, output, size)
    expect(menu).to_be_focused()
    menu.click()
    cancel.click()
    expect(menu).to_be_focused()
    menu.click()
    page.evaluate("history.back()")
    expect(dialog).to_be_hidden()
    expect(app).to_have_attribute("data-page", "home")
    menu.click()
    assert page.evaluate("window.jianzBack()") is True
    expect(dialog).to_be_hidden()
    expect(menu).to_be_focused()

    # Both system dismissal paths must leave a nested route and its scroll alone.
    main.locator('[data-act=open][data-id="campus-ai"]').first.click()
    expect(app).to_have_attribute("data-page", "detail")
    level = main.evaluate("el => {el.scrollTop=100;return el.scrollTop}")
    for back in ("history.back()", "window.jianzBack()"):
        menu.click()
        page.evaluate(back)
        expect(dialog).to_be_hidden()
        expect(app).to_have_attribute("data-page", "detail")
        assert abs(main.evaluate("el => el.scrollTop") - level) <= 1
    main.locator('[data-act=back]').click()
    expect(app).to_have_attribute("data-page", "home")

    menu.click()
    work.click()
    expect(app).to_have_attribute("data-page", "publish")
    expect(main.locator("h1")).to_be_focused()
    main.locator('[data-act=back]').click()
    expect(menu).to_be_focused()
    menu.click()
    work.click()
    form = main.locator('form[data-form="publish"]')
    for name, value in {"title": "开放日导览", "short": "查找校园展位", "desc": "供校内试用",
                        "sample": "报告厅", "expected": "列出楼层和入口"}.items():
        form.locator(f'[name="{name}"]').fill(value)
    form.locator('button[type=submit]').click()
    expect(app).to_have_attribute("data-page", "detail")
    expect(main.locator(".detailtitle")).to_contain_text("开放日导览")
    app.locator('.dockbtn[data-act=tab][data-id="2"]').click()
    menu.tap()
    article.click()
    expect(app).to_have_attribute("data-page", "newpost")
    form = main.locator('form[data-form="forum-post"]')
    form.locator('[name=title]').fill("导览试用反馈")
    form.locator('[name=text]').fill("希望加入无障碍入口的位置。")
    form.locator('button[type=submit]').click()
    expect(app).to_have_attribute("data-page", "thread")
    expect(main).to_contain_text("希望加入无障碍入口的位置。")
    page.reload()
    app.locator('.dockbtn[data-act=tab][data-id="2"]').click()
    expect(main).to_contain_text("导览试用反馈")
    app.locator('.dockbtn[data-act=tab][data-id="3"]').click()
    expect(main).to_contain_text("开放日导览")
    assert not errors, errors
    context.close()
    return {"viewport": size, "motion": motion, "sheetBounds": bounds, "handleGesture": gesture,
            "pageErrors": errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", nargs="?", type=Path, default=PROJECT / "灵感星球-首页预览.html")
    parser.add_argument("--output", type=Path, help="Save screenshots and the verification record here")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        cases = [((390, 844), "no-preference"), ((320, 360), "reduce"), ((438, 533), "no-preference")]
        results = [verify(browser, args.preview.resolve().as_uri(), args.output, size, motion)
                   for size, motion in cases]
        browser.close()
    result = json.dumps({"status": "passed", "runs": results}, ensure_ascii=False, indent=2)
    if args.output:
        (args.output / "compose.json").write_text(result, encoding="utf-8")
    print(result)
