"""Exercise community routes using real mobile controls and a fresh local account."""
import argparse
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright


PROJECT = Path(__file__).resolve().parents[2]


def verify(browser, url, width, output=None):
    page = browser.new_page(viewport={"width": width, "height": 844}, is_mobile=True,
                            has_touch=True, reduced_motion="reduce")
    page.set_default_timeout(6000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    root = page.locator("#jz-pocket-062")
    main = page.locator("main")
    captured = []

    def screenshot(key):
        if output:
            folder = output / "screens"
            folder.mkdir(parents=True, exist_ok=True)
            page.evaluate("document.fonts.ready")
            main.evaluate("el => Promise.all([...el.querySelectorAll('img')].map(img => img.decode()))")
            page.locator("#jz-toast").wait_for(state="hidden")
            if main.locator(":focus:is(input,textarea)").count():
                main.locator(":focus").blur()
            main.evaluate("el => el.scrollTop=0")
            page.screenshot(path=str(folder / (key + ".png")), animations="disabled")
            captured.append(key)

    def click(action, key=None):
        selector = f'[data-act="{action}"]'
        if key is not None:
            selector += f'[data-id="{key}"]'
        page.locator(selector + ":visible").first.click()

    def check(route):
        expect(root).to_have_attribute("data-page", route)
        assert main.evaluate("el => el.scrollWidth <= el.clientWidth+1"), route
        expect(main.locator(".planet-art-empty")).to_have_count(0)

    def submit(form):
        main.locator(f'[data-form="{form}"] button[type="submit"]').click()

    def photo(size, name):
        buffer = io.BytesIO()
        Image.new("RGB", size, "#73618b").save(buffer, format="PNG")
        return {"name": name, "mimeType": "image/png", "buffer": buffer.getvalue()}

    click("tab", "3")
    check("mine")
    expect(main.locator(".empty h3")).to_have_text("还没有发布作品")
    screenshot("mine")
    click("tab", "2")
    check("forum")
    screenshot("forum")
    click("forum-thread", "p1")
    check("thread")
    screenshot("thread")
    click("back")
    click("forum-mode", "比赛组队")
    expect(main.locator(".social-card").first).to_contain_text("挑战杯组队")
    click("forum-tab", "activity")
    expect(main.locator(".activity-empty")).to_contain_text("还没有新的互动")
    screenshot("forum-activity")
    click("forum-tab", "messages")
    screenshot("forum-messages")
    click("dm", "lab")
    check("chat")
    click("back")
    click("forum-new")
    check("newpost")
    screenshot("newpost")
    main.locator('[name="title"]').fill("配图草稿")
    main.locator('[name="text"]').fill("保留输入和配图原比例。")
    poster = PROJECT / "ui/assets/poster.webp"
    with Image.open(poster) as source:
        poster_ratio = source.width / source.height
    main.locator('[name="articleImages"]').set_input_files([
        {"name": "社团双色印刷.webp", "mimeType": "image/webp", "buffer": poster.read_bytes()},
        photo((90, 360), "portrait.png")])
    thumbnails = main.locator('[data-act="forum-draft-photo"]')
    expect(thumbnails).to_have_count(2)
    thumbnails.first.click()
    check("photo")
    expect(main.locator("h1")).to_have_text("图片 1 / 2")
    assert main.locator(".photo-view img").evaluate(
        "(el,ratio) => el.complete && Math.abs(el.clientWidth / el.clientHeight - ratio) < .02", poster_ratio)
    screenshot("photo")
    click("back")
    expect(main.locator('[name="title"]')).to_have_value("配图草稿")
    click("forum-remove-photo", "0")
    expect(thumbnails).to_have_count(1)
    main.locator('[data-choice="kind"] .choice-head').click()
    main.get_by_role("radio", name="经验分享").click()
    submit("forum-post")
    check("thread")
    expect(main.locator(".social-card")).to_contain_text("经验分享")
    main.locator('[data-act="forum-photo"]').click()
    check("photo")
    expect(main.locator("h1")).to_have_text("图片 1 / 1")
    assert main.locator(".photo-view img").evaluate(
        "el => el.complete && Math.abs(el.clientWidth / el.clientHeight - .25) < .01")
    click("back")
    click("forum-like")
    click("forum-focus-reply")
    expect(main.locator('[name="text"]')).to_be_focused()
    main.locator('[name="text"]').fill("已核对。")
    submit("forum-reply")
    expect(main.locator(".reply-section")).to_contain_text("已核对。")
    click("tab", "3")
    click("desk-mode", "liked")
    expect(main.locator(".empty")).to_contain_text("还没有点赞作品")
    click("desk-mode", "works")
    click("publish")
    check("publish")
    screenshot("publish")
    for key, value in {"title": "小组复习清单", "short": "按科目整理重点。", "desc": "复习记录",
                       "sample": "数学", "expected": "数学复习计划"}.items():
        main.locator(f'[name="{key}"]').fill(value)
    main.locator('[name="upload"]').set_input_files(PROJECT / "ui/assets/grid.webp")
    expect(main.locator("#jz-cover-preview")).to_have_attribute("src", re.compile("^data:image/jpeg;"))
    submit("publish")
    check("detail")
    click("edit-work")
    check("edit-work")
    expect(main.locator('[name="title"]')).to_have_value("小组复习清单")
    expect(main.locator('[name="sample"]')).to_have_value("数学")
    main.locator('[name="version"]').fill("1.1")
    main.locator('[name="short"]').fill("按科目整理复习和任务。")
    screenshot("edit-work")
    submit("edit-work")
    expect(main.locator(".detailtitle")).to_contain_text("按科目整理复习和任务。")
    click("tab", "1")
    click("open", "poster")
    click("save-work", "poster")
    click("back")
    for work in ["field", "campus-ai"]:
        click("open", work)
        if work == "field":
            click("like", work)
        click("experience", work)
        submit("trial")
        expect(main.locator(".demoout")).to_be_visible()
        click("back")
        click("back")
    click("tab", "3")
    # Retapping the current tab pops its nested reading/editing route.
    if root.get_attribute("data-page") != "mine":
        click("tab", "3")
    for mode, names in [("liked", ["石迹手记"]), ("saved", ["社团印刷室"]), ("recent", ["校园智能助手","石迹手记"])]:
        click("desk-mode", mode)
        check("mine")
        expect(main.locator(f'[data-shelf="{mode}"] .profile-items .name')).to_have_text(names)
        expect(main.locator(".desk-tabs .active")).to_contain_text(str(len(names)))
        screenshot("mine-"+mode)
    click("open", "field")
    check("detail")
    expect(main.locator(".detailtitle")).to_contain_text("石迹手记")
    assert not errors, errors
    page.close()
    print(f"PASS {width}px forum, activity and messages, compose and reply, two image shapes, "
          "publish and edit, and populated liked/saved/recent shelves", flush=True)
    return {"width": width, "height": 844, "passed": True, "pageErrors": errors, "screens": captured}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path, nargs="?",
                        default=PROJECT / "灵感星球-首页预览.html")
    parser.add_argument("--output", type=Path, help="Save 390px screenshots and verification record here")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-proxy-server"])
        records = [verify(browser, args.preview.resolve().as_uri(), width, args.output if width == 390 else None)
                   for width in [390, 320]]
        browser.close()
    if args.output:
        record = {"verifiedAt": datetime.now(timezone.utc).isoformat(), "runs": records,
                  "checks": ["forum categories / activity / local DMs", "draft image open / delete / preservation",
                             "article submit / like / reply", "original image proportions", "publish / edit / cover upload",
                             "per-work likes, bookmarks and chronological trial history", "no horizontal overflow"]}
        (args.output / "community.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8")
