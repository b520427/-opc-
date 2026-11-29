"""Verify the forum timeline's mobile density, direct actions and image attachments."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
MEASURE = """() => {
  const box=e=>{const r=e.getBoundingClientRect();return {x:Math.round(r.x),y:Math.round(r.y),w:Math.round(r.width),h:Math.round(r.height)}};
  const main=document.querySelector('main'), rows=[...main.querySelectorAll('.social-card')];
  const first=rows[0], footer=first.querySelector('.social-tools'), p=first.querySelector('.post-link');
  const r=rows.map(box), m=main.getBoundingClientRect();
  return {width:innerWidth,scroller:box(main),head:box(main.querySelector('.section-mast')),rows:r,
    fullyVisible:rows.filter(e=>e.getBoundingClientRect().bottom<=m.bottom&&e.getBoundingClientRect().top>=m.top).length,
    rowGap:r[1].y-r[0].y-r[0].h, author:box(first.querySelector('.social-by')),body:box(p),
    actions:[...footer.querySelectorAll('button')].map(box),
    rootOverflow:main.scrollWidth-main.clientWidth};
}"""


def exercise(browser, url, width, mode, out):
    context = browser.new_context(viewport={"width": width, "height": 844}, has_touch=True,
                                  is_mobile=True, reduced_motion=mode)
    page = context.new_page()
    page.set_default_timeout(6500)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.goto(url)
    page.locator('[data-act=tab][data-id="2"]:visible').first.click()
    main = page.locator("main")
    posts = main.locator(".com-timeline article")
    expect(posts).to_have_count(3)
    page.evaluate("document.fonts.ready")
    main.evaluate("e=>Promise.all([...e.querySelectorAll('img')].map(i=>i.decode()))")
    page.screenshot(path=str(out / f"forum-{width}.png"), animations="disabled")
    metrics = page.evaluate(MEASURE)
    assert metrics["rootOverflow"] == 0 and metrics["fullyVisible"] >= 2, metrics
    assert abs(metrics["rowGap"]) <= 1
    assert all(a["w"] >= 44 and a["h"] >= 44 for a in metrics["actions"])

    first = posts.first
    like = first.get_by_role("button", name="点赞", exact=True)
    like.focus()
    # Detect replacement of the focused DOM node, not merely an identical-looking label.
    like.evaluate("e=>{window.testLikeNode=e;window.testScroll=document.querySelector('main').scrollTop}")
    like.press("Space")
    expect(like).to_have_attribute("aria-pressed", "true")
    expect(like).to_be_focused()
    assert like.evaluate("e=>e===window.testLikeNode && document.querySelector('main').scrollTop===window.testScroll")
    assert like.locator("svg").evaluate("s=>s.getAnimations().some(a=>a.effect.getTiming().duration===230)") == (mode != "reduce")
    like.press("Enter")
    expect(like).to_have_attribute("aria-pressed", "false")
    quote = first.locator(".quoted")
    quote.press("Enter")
    expect(page.locator("#jz-pocket-062")).to_have_attribute("data-page", "detail")
    page.keyboard.press("Escape")
    expect(quote).to_be_focused()
    reply = first.locator('[data-act="forum-write-reply"]')
    reply.press("Enter")
    field = main.get_by_role("textbox", name="回复内容")
    expect(field).to_be_focused()
    field.fill("我在核对这条回复。")
    field.press("Enter")
    added = main.locator(".reply-arrived")
    expect(added).to_contain_text("我在核对这条回复。")
    expect(added).to_be_focused()
    assert added.evaluate("e=>getComputedStyle(e).animationName==='com-reply-arrived'") == (mode != "reduce")
    page.keyboard.press("Escape")
    expect(reply).to_be_focused()
    expect(reply).to_contain_text("2")
    category = main.get_by_role("button", name="比赛组队", exact=True)
    category.press("Enter")
    expect(category).to_be_focused()
    expect(posts).to_have_count(1)
    expect(posts.first).to_contain_text("挑战杯组队")
    main.get_by_role("button", name="全部", exact=True).click()
    expect(posts).to_have_count(3)

    if width == 390:
        main.locator('[data-act="forum-new"]').click()
        main.locator('[name=title]').fill("三张校园作品配图")
        main.locator('[name=text]').fill("实测配图原始顺序、预览和键盘返回。")
        paths = [ROOT / "ui/assets" / name for name in ["poster.webp", "grid.webp", "field.webp"]]
        main.locator('[name=articleImages]').set_input_files(paths)
        expect(main.locator('[data-act="forum-draft-photo"]')).to_have_count(3)
        main.locator('[data-form="forum-post"] [type=submit]').click()
        expect(main.locator("h1")).to_have_text("帖子详情")
        page.keyboard.press("Escape")
        attach = posts.first.locator('[data-act="forum-photo"]')
        expect(attach).to_have_count(3)
        for i in range(3):
            attach.nth(i).press("Enter")
            expect(main.locator("h1")).to_have_text(f"图片 {i+1} / 3")
            expect(main.locator(".photo-view img")).to_be_visible()
            page.keyboard.press("Escape")
            expect(attach.nth(i)).to_be_focused()
        page.screenshot(path=str(out / "forum-390-media.png"), animations="disabled")
        main.locator('[data-act=forum-thread]').first.click()
        expect(main.locator("time")).to_have_attribute("datetime", re.compile(r"^\d{4}-"))
        main.evaluate("e=>e.scrollTop=0")
        page.screenshot(path=str(out / "thread-390-media.png"), animations="disabled")
    assert not errors, errors
    context.close()
    return {**metrics, "reducedMotion": mode, "pageErrors": errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        runs = [exercise(browser, args.preview.resolve().as_uri(), w, m, args.out)
                for w, m in [(320, "reduce"), (390, "no-preference"), (430, "reduce")]]
        browser.close()
    record = {"at": datetime.now(timezone.utc).isoformat(), "status": "passed",
              "htmlSha256": hashlib.sha256(args.preview.read_bytes()).hexdigest(), "runs": runs,
              "checks": ["44px action targets without horizontal overflow", "keyboard like / unlike retains node, focus and scroll",
                         "heart motion and reply insertion respect reduced motion", "quoted work and return restores focus",
                         "reply shortcut focuses composition; new reply renders, count updates, Back restores focus",
                         "keyboard category selection retains focus and filters posts", "publish three real images; open each and return"]}
    (args.out / "timeline.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf8")
    print("PASS", [(r["width"], r["fullyVisible"], r["rows"][0]["h"]) for r in runs], flush=True)
