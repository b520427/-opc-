"""Read-only review-tool regression over chat media and share dialogs.

Set REVIEW_TEAM_URL to the private guided invitation and NOV25_APP_URL to the
deployed frontend. Every device gets a fresh anonymous browser context. This
script never names a reviewer, opens a comment draft, saves/replies to a review,
resolves a review, or sends a business message. Image drafts stay in memory.

--adapter can substitute a proposed adapter in this isolated browser only.
Screenshots omit the invitation page; exceptions never print private URLs.
"""
import argparse
import json
import os
import re
import sys
import traceback
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from test_nov25_correspondence import (
    COLORS, DEVICES, PUBLIC_ID, SHARE, SHEET, VIEWER, admitted_page, app_thread,
    choose_images, click, open_chat, open_media, public_detail, route, sample_png,
)
from test_review_clearance import center_is_reachable
from test_team_review import harness, press, tool


STEP = "configure"
RESULTS = []


def step(text):
    global STEP
    STEP = text
    print(text, flush=True)


def hit_press(locator, mobile):
    expect(locator).to_be_visible()
    expect(locator).to_be_enabled()
    assert center_is_reachable(locator), "Control center is obstructed"
    press(locator, mobile)


def preserve_host(page):
    expect(harness(page)).to_have_count(1)
    harness(page).evaluate("""host => {
      window.__correspondenceReviewHost=host;
      window.__correspondenceReviewParent=host.parentNode;
    }""")


def check_host(page, owner):
    expect(harness(page)).to_have_count(1)
    page.wait_for_function("""selector => {
      const host=document.querySelector('page-harness-root');
      const parent=selector?document.querySelector(selector):window.__correspondenceReviewParent;
      return host && host===window.__correspondenceReviewHost && host.parentNode===parent
        && (!selector || host.matches(':popover-open'));
    }""", arg=owner)


def check_list(page, mobile):
    listing = harness(page).get_by_test_id("review-list")
    hit_press(tool(page, "review"), mobile)
    expect(listing).to_be_visible()
    hit_press(listing.locator(".rv-head .x"), mobile)
    expect(listing).to_be_hidden()


def readonly_pick(page, target, mobile, screens, name):
    """Actually select a control, validate its highlight, then dismiss."""
    target.scroll_into_view_if_needed()
    expect(target).to_be_visible()
    assert center_is_reachable(target), "Product target is obstructed before picking"
    rect = target.bounding_box()
    assert rect and rect["width"] > 0 and rect["height"] > 0
    x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2
    hit_press(tool(page, "pick"), mobile)
    root = harness(page)
    expect(root.locator(".catcher")).to_be_visible()
    if mobile:
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y)
        page.mouse.click(x, y)
    comment = root.get_by_test_id("pick-comment")
    expect(comment).to_be_visible()
    expect(comment).to_be_enabled()
    assert center_is_reachable(comment), "Selected-item comment action is obstructed"
    expect(root.get_by_test_id("review-form")).to_be_hidden()
    highlight = root.locator(".hl:visible").last.bounding_box()
    assert highlight, "Picker did not show a highlight"
    assert highlight["x"] - 3 <= x <= highlight["x"] + highlight["width"] + 3
    assert highlight["y"] - 3 <= y <= highlight["y"] + highlight["height"] + 3
    assert highlight["width"] <= rect["width"] + 8, "Picker selected a broader ancestor"
    assert highlight["height"] <= rect["height"] + 8, "Picker selected a broader ancestor"
    page.screenshot(path=screens / f"{name}-picked.png", animations="disabled")
    hit_press(root.get_by_test_id("pick-close"), mobile)
    if root.locator(".catcher").is_visible():
        hit_press(tool(page, "pick"), mobile)
    expect(root.locator(".catcher")).to_be_hidden()
    expect(comment).to_be_hidden()
    expect(root.get_by_test_id("review-form")).to_be_hidden()


def phase(page, mobile, owner, target, screens, name):
    step(f"CHECK {name}")
    panel = page.locator(owner) if owner else None
    if panel:
        expect(panel).to_be_visible()
    check_host(page, owner)
    check_list(page, mobile)
    readonly_pick(page, target, mobile, screens, name)
    check_host(page, owner)
    if panel:
        expect(panel).to_be_visible()
    # Open again after picker teardown to catch stale overlays/inert state.
    check_list(page, mobile)
    RESULTS.append({"phase": name, "hostPreserved": True, "opinionsOpened": True,
                    "pickerSelectedControl": True, "pickerDismissed": True})


def shares(page, mobile, screens, label):
    public_detail(page, mobile)
    opener = page.locator(f'[data-work-share="{PUBLIC_ID}"]')
    click(opener, mobile)
    sheet = page.locator(SHARE)
    expect(sheet).to_have_attribute("data-pane", "hub")
    phase(page, mobile, SHARE, sheet.locator('[data-share-action=wechat]'),
          screens, label + "-share-hub")
    click(sheet.locator('[data-share-action=contacts]'), mobile)
    expect(sheet).to_have_attribute("data-pane", "contacts")
    query = sheet.locator('input[aria-label="搜索联系人"]')
    query.fill("赵老师")
    phase(page, mobile, SHARE, query, screens, label + "-share-contacts")
    expect(query).to_have_value("赵老师")
    click(sheet.locator('[data-share-peer=teacher]'), mobile)
    expect(sheet).to_have_attribute("data-pane", "confirm")
    sheet.locator("#ps-note").fill("只检查留言界面，不发送")
    phase(page, mobile, SHARE, sheet.locator('[data-share-action=send]'),
          screens, label + "-share-confirm")
    expect(sheet.locator("#ps-note")).to_have_value("只检查留言界面，不发送")
    click(sheet.locator('[data-share-action=back]'), mobile)
    expect(sheet).to_have_attribute("data-pane", "contacts")
    check_host(page, SHARE)
    click(sheet.locator('[data-share-action=back]'), mobile)
    expect(sheet).to_have_attribute("data-pane", "hub")
    click(sheet.locator('[data-share-action=wechat]'), mobile)
    expect(sheet).to_have_attribute("data-pane", "wechat")
    phase(page, mobile, SHARE, sheet.locator('[data-share-target=timeline]'),
          screens, label + "-share-wechat")
    # Picking a control must not invoke its real business action.
    expect(sheet.locator('[data-share-target=friend]')).to_have_attribute("aria-pressed", "true")
    click(sheet.locator('[data-share-action=close]'), mobile)
    expect(sheet).to_be_hidden()
    expect(opener).to_be_focused()
    phase(page, mobile, None, opener, screens, label + "-share-restored")


def media(page, mobile, screens, label):
    open_chat(page, mobile)
    baseline = app_thread(page)
    panel = open_media(page, mobile, "images")
    phase(page, mobile, SHEET, panel.locator('[data-mm=choose-images]'),
          screens, label + "-images-empty")
    choose_images(page, panel, mobile, [sample_png("review-one.png", COLORS),
                                       sample_png("review-two.png", COLORS[::-1])])
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    phase(page, mobile, SHEET, panel.locator('[data-mm=send-images]'),
          screens, label + "-images-draft")
    click(panel.locator('[data-mm=preview-draft]').first, mobile)
    viewer = page.locator(VIEWER)
    expect(viewer).to_be_visible()
    expect(panel).to_be_visible()
    phase(page, mobile, VIEWER, viewer.locator('[data-mv=next]'),
          screens, label + "-image-viewer")
    click(viewer.locator('[data-mv=next]'), mobile)
    check_host(page, VIEWER)
    click(viewer.locator('[data-mv=close]'), mobile)
    expect(viewer).to_be_hidden()
    expect(panel.locator('[data-mm=preview-draft]').first).to_be_focused()
    phase(page, mobile, SHEET, panel.locator('[data-mm=remove-image]').last,
          screens, label + "-image-viewer-return")
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    click(panel.locator('[data-mm=close]'), mobile)
    expect(panel).to_be_hidden()
    expect(page.locator('[data-msg-action=tools]')).to_be_focused()
    check_host(page, None)
    panel = open_media(page, mobile, "works")
    phase(page, mobile, SHEET, panel.locator('[name=chatWorkSearch]'),
          screens, label + "-works-list")
    click(panel.locator('[data-mm=scope][data-scope=all]'), mobile)
    panel.locator('[name=chatWorkSearch]').fill("石迹手记")
    check_host(page, SHEET)
    click(panel.locator(f'[data-mm=select-work][data-work="{PUBLIC_ID}"]'), mobile)
    phase(page, mobile, SHEET, panel.locator('[data-mm=send-work]'),
          screens, label + "-work-confirm")
    click(panel.locator('[data-mm=back]'), mobile)
    phase(page, mobile, SHEET, panel.locator('[name=chatWorkSearch]'),
          screens, label + "-work-back")
    click(panel.locator('[data-mm=close]'), mobile)
    expect(panel).to_be_hidden()
    expect(page.locator('[data-msg-action=tools]')).to_be_focused()
    phase(page, mobile, None, page.locator('[data-msg-action=tools]'),
          screens, label + "-media-restored")
    assert app_thread(page) == baseline, "Read-only check unexpectedly sent a chat message"


def verify(target, devices, screens, adapter):
    assert urlsplit(target).scheme in ("http", "https"), "A served app is required"
    assert os.getenv("REVIEW_TEAM_URL"), "Set REVIEW_TEAM_URL to the guided invitation"
    screens.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for label in devices:
                viewport, mobile = DEVICES[label]
                step(f"RUN {label} readonly correspondence review")
                context = browser.new_context(viewport=viewport, has_touch=mobile, is_mobile=mobile,
                    locale="zh-CN", timezone_id="Asia/Shanghai", reduced_motion="reduce")
                try:
                    page = admitted_page(context, target)
                    page.set_default_timeout(12000)
                    if adapter:
                        entry = context.request.get(target).text()
                        source = re.search(r'<script defer src="([^"]+)" data-team-review-modal', entry)
                        assert source, "Deployed review adapter was not found"
                        page.route("**/" + source[1], lambda request: request.fulfill(
                            path=str(adapter), content_type="application/javascript"))
                    errors = []
                    page.on("pageerror", lambda error: errors.append(type(error).__name__))
                    page.goto(target, wait_until="domcontentloaded")
                    route(page, "home")
                    expect(tool(page, "review")).to_be_visible()
                    preserve_host(page)
                    shares(page, mobile, screens, label)
                    media(page, mobile, screens, label)
                    assert not errors, "Uncaught page error during readonly review"
                    print(f"PASS {label} readonly review; no nickname/note/message saved", flush=True)
                except Exception:
                    if "page" in locals():
                        page.screenshot(path=screens / f"failed-{label}.png", animations="disabled")
                    raise
                finally:
                    context.close()
        finally:
            browser.close()
            (screens / "review-results.json").write_text(json.dumps({
                "readOnly": True, "phases": RESULTS, "completed": sys.exc_info()[0] is None,
            }, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", default=os.getenv("NOV25_APP_URL", ""))
    parser.add_argument("--devices", nargs="+", choices=DEVICES, default=list(DEVICES))
    parser.add_argument("--screens", type=Path, required=True)
    parser.add_argument("--adapter", type=Path)
    args = parser.parse_args()
    for variable in ("DEBUG", "PWDEBUG"):
        os.environ.pop(variable, None)
    try:
        verify(args.target, args.devices, args.screens,
               args.adapter.resolve(strict=True) if args.adapter else None)
    except Exception as error:
        frames = [f"{frame.name}:{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__)
                  if Path(frame.filename).resolve().parent == Path(__file__).resolve().parent]
        print(f"FAIL [{STEP}] {type(error).__name__} ({' > '.join(frames)})",
              file=sys.stderr, flush=True)
        sys.exit(1)
