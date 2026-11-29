"""Check review tools over the campus filter and publish dialogs in Chromium.

Use the same REVIEW_URL, REVIEW_APP_ORIGIN and optional Basic credentials as
test_team_review.py. Run with --probe for a desktop/mobile hit test that does
not create a nickname or a note. A full run saves one marked note. Use
--existing-marker to read an earlier note and inspect picker anchors only:
that mode never opens a new comment editor or changes a reviewer nickname.
"""
import argparse
import os
import re
import sys
import traceback
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from test_team_review import (
    InputError, configuration, harness, join, open_thread, origin, page_for, press, tool,
)


COLLEGE = "地球科学学院"
current_step = "Loading browser configuration"


def step(text):
    global current_step
    current_step = text
    print(text, flush=True)


def open_filters(page, mobile):
    app = page.locator("#jz-pocket-062")
    press(app.get_by_role("button", name="作品广场", exact=True), mobile)
    expect(app).to_have_attribute("data-page", "discover")
    press(app.locator("main [data-act=filters]"), mobile)
    dialog = page.locator("#jz-filters[open]")
    expect(dialog).to_have_attribute("data-phase", "open")
    group = dialog.locator('[data-choice="college"]')
    expect(group.locator(".choice-head")).to_have_attribute("aria-expanded", "true")
    option = group.get_by_role("radio", name=COLLEGE, exact=True)
    expect(option).to_have_attribute("aria-checked", "false")
    return dialog, option


def check_list(page, mobile):
    review_list = harness(page).get_by_test_id("review-list")
    press(tool(page, "review"), mobile)
    expect(review_list).to_be_visible()
    press(review_list.locator(".rv-head .x"), mobile)
    expect(review_list).to_be_hidden()


def start_note(page, dialog, target, label, mobile):
    # Click the text itself. The browser may pick either its span/strong or the
    # surrounding control. Ascending beyond that control would anchor the wrong UI.
    text = target.get_by_text(label, exact=True)
    text.scroll_into_view_if_needed()
    press(tool(page, "pick"), mobile)
    root = harness(page)
    expect(root.locator(".catcher")).to_be_visible()
    box = text.bounding_box()
    if not box:
        raise AssertionError("the modal option has no visible bounds")
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    if mobile:
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y)
        page.mouse.click(x, y)
    press(root.get_by_test_id("pick-comment"), mobile)
    form = root.get_by_test_id("review-form")
    expect(form).to_be_visible()
    expect(form.locator(".rv-desc")).to_have_text(label)
    selector = form.locator(".rv-target").get_attribute("title")
    if not selector or not target.evaluate(
        "(control, selector) => control.contains(document.querySelector(selector))", selector
    ):
        raise AssertionError("the selected element does not belong to the modal option")
    expect(dialog).to_be_visible()
    return form


def type_note(page, form, text, mobile):
    field = form.get_by_test_id("review-comment")
    press(field, mobile)
    expect(field).to_be_focused()
    # Browser text input targets the actual focused field, including for Chinese
    # text. Setting the DOM value would mask an inert or stolen-focus failure.
    page.keyboard.insert_text(text)
    expect(field).to_have_value(text)


def read_saved(page, dialog, option, note, author, mobile):
    thread = open_thread(page, note, mobile)
    expect(thread.get_by_test_id("review-say")).to_have_text(note)
    expect(thread.locator(".rv-by").first).to_contain_text(author)
    expect(thread.locator(".rv-quote")).to_have_text(COLLEGE)
    expect(dialog).to_be_visible()
    expect(option).to_have_attribute("aria-checked", "false")
    number = thread.locator(".rv-head b").first.text_content().strip()
    if not re.fullmatch(r"#\d+", number):
        raise AssertionError("the saved review lacks a visible thread number")
    evidence = thread.locator(".rv-tech-body").text_content().strip().splitlines()
    if not evidence or not option.evaluate("""(el, selector) => {
        try {
            const nodes=document.querySelectorAll(selector);
            return nodes.length === 1 && el.contains(nodes[0]);
        } catch { return false; }
    }""", evidence[0]):
        raise AssertionError("saved review text is readable but the stored selector no longer resolves to the college option")
    return number


def check_publish(page, mobile):
    press(page.locator("#jz-pocket-062 [data-act=compose-menu]"), mobile)
    dialog = page.locator("#planet-compose-sheet[open]")
    target = dialog.get_by_role("button", name="写文章", exact=True)
    expect(target).to_be_visible()
    check_list(page, mobile)
    step("Mobile: touch the publish dialog's article label and verify its recorded anchor")
    form = start_note(page, dialog, target, "写文章", mobile)
    type_note(page, form, "发布菜单输入检查，取消保存。", mobile)
    press(form.locator(".rv-head .x"), mobile)
    expect(form).to_be_hidden()
    press(dialog.get_by_role("button", name="关闭发布菜单"), mobile)
    expect(dialog).to_be_hidden()


def probe(page, config, mobile):
    link, _, app, _, _ = config
    page.goto(link, wait_until="domcontentloaded")
    if origin(page.url) != app:
        raise AssertionError("invitation did not land on the app")
    expect(tool(page, "pick")).to_be_enabled()
    open_filters(page, mobile)
    hits = []
    for action in ("pick", "review"):
        button = tool(page, action)
        expect(button).to_be_visible()
        hit = button.evaluate("""button => {
            const r = button.getBoundingClientRect();
            const x = r.x + r.width / 2, y = r.y + r.height / 2;
            let el = document.elementFromPoint(x, y);
            while (el?.shadowRoot) {
                const inner = el.shadowRoot.elementFromPoint(x, y);
                if (!inner || inner === el) break;
                el = inner;
            }
            return !!el && button.contains(el);
        }""")
        print(f"  {action} center receives pointer: {hit}", flush=True)
        hits.append(hit)
    return all(hits)


def pick_readonly(page, dialog, target, label, mobile):
    """Inspect the selected highlight and action menu, without opening a draft."""
    text = target.get_by_text(label, exact=True)
    text.scroll_into_view_if_needed()
    press(tool(page, "pick"), mobile)
    root = harness(page)
    expect(root.locator(".catcher")).to_be_visible()
    rect = text.bounding_box()
    if not rect:
        raise AssertionError("the readonly picker target has no bounds")
    x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2
    if mobile:
        page.touchscreen.tap(x, y)
    else:
        page.mouse.move(x, y)
        page.mouse.click(x, y)
    comment = root.get_by_test_id("pick-comment")
    expect(comment).to_be_visible()
    expect(comment).to_be_enabled()
    expect(root.get_by_test_id("review-form")).to_be_hidden()
    # The highlight may describe the label or its control. Both must contain
    # the exact click point; the picker must not silently select the whole page.
    highlight = root.locator(".hl:visible").last.bounding_box()
    control = target.bounding_box()
    if not highlight or not control:
        raise AssertionError("the readonly picker did not expose a highlight")
    assert highlight["x"] - 3 <= x <= highlight["x"] + highlight["width"] + 3
    assert highlight["y"] - 3 <= y <= highlight["y"] + highlight["height"] + 3
    assert highlight["width"] <= control["width"] + 8
    assert highlight["height"] <= control["height"] + 8
    press(root.get_by_test_id("pick-close"), mobile)
    if root.locator(".catcher").is_visible():
        press(tool(page, "pick"), mobile)
    expect(comment).to_be_hidden()
    expect(root.get_by_test_id("review-form")).to_be_hidden()
    expect(dialog).to_be_visible()


def verify_existing_readonly(desktop, mobile, config, note, author):
    """Read one persisted record on two devices; never create/edit reviewer data."""
    step("Desktop: anonymously read the existing review and its saved college selector")
    a = join(desktop, config, None, False)
    dialog, option = open_filters(a, False)
    number = read_saved(a, dialog, option, note, author, False)
    step("Desktop: reload and verify the same persisted review")
    a.reload(wait_until="domcontentloaded")
    dialog, option = open_filters(a, False)
    assert read_saved(a, dialog, option, note, author, False) == number
    a.reload(wait_until="domcontentloaded")
    dialog, option = open_filters(a, False)
    check_list(a, False)
    step("Desktop: inspect the college picker without opening a draft")
    pick_readonly(a, dialog, option, COLLEGE, False)
    expect(option).to_have_attribute("aria-checked", "false")

    step("Mobile: anonymously read the same review inside the filter dialog")
    b = join(mobile, config, None, True)
    dialog, option = open_filters(b, True)
    assert read_saved(b, dialog, option, note, author, True) == number
    b.reload(wait_until="domcontentloaded")
    dialog, option = open_filters(b, True)
    step("Mobile: inspect the college picker without opening a draft")
    pick_readonly(b, dialog, option, COLLEGE, True)
    expect(option).to_have_attribute("aria-checked", "false")
    press(dialog.get_by_role("button", name="取消", exact=True), True)
    expect(dialog).to_be_hidden()
    step("Mobile: inspect the publish picker and review list without opening a draft")
    press(b.locator("#jz-pocket-062 [data-act=compose-menu]"), True)
    publish = b.locator("#planet-compose-sheet[open]")
    target = publish.get_by_role("button", name="写文章", exact=True)
    check_list(b, True)
    pick_readonly(b, publish, target, "写文章", True)
    press(publish.get_by_role("button", name="关闭发布菜单"), True)
    expect(publish).to_be_hidden()
    print(f"PASS readonly existing {number}: persisted text/author/quote/selector, reload, "
          "desktop/mobile picker targets, two dialogs; no nickname or comment draft", flush=True)


def verify(probe_only, existing_marker):
    config = configuration()
    marker = existing_marker or uuid4().hex[:12]
    author = f"QA桌面-{marker}"
    note = f"[QA 弹窗回归 {marker}] 学院筛选意见，请忽略。"
    step(f"Starting modal QA {marker}")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            desktop = browser.new_context(viewport={"width": 1366, "height": 880}, locale="zh-CN")
            mobile = browser.new_context(**pw.devices["Pixel 7"], locale="zh-CN")
            for context in (desktop, mobile):
                context.set_default_timeout(12000)
            expect.set_options(timeout=12000)
            if probe_only:
                _, control, app, user, password = config
                checks = []
                for context, touch in ((desktop, False), (mobile, True)):
                    step("Probing expanded filter on " + ("mobile" if touch else "desktop"))
                    page = page_for(context, {control, app}, user, password)
                    checks.append(probe(page, config, touch))
                if not all(checks):
                    raise AssertionError("modal blocks reviewer buttons")
                print("PASS modal toolbar hit tests on desktop and mobile", flush=True)
                return

            if existing_marker:
                verify_existing_readonly(desktop, mobile, config, note, author)
                return

            step("Desktop: open the expanded filter and use the review list")
            a = join(desktop, config, None if existing_marker else author, False)
            dialog, option = open_filters(a, False)
            check_list(a, False)
            if existing_marker:
                step("Desktop: verify the existing review number, saved target, author and quote before opening drafts")
                first_number = read_saved(a, dialog, option, note, author, False)
                step(f"Desktop: read existing review {first_number} with its saved college selector")
                a.reload(wait_until="domcontentloaded")
                dialog, option = open_filters(a, False)
            step("Desktop: pick the specific college and enter Chinese with keyboard focus")
            form = start_note(a, dialog, option, COLLEGE, False)
            type_note(a, form, note, False)
            if existing_marker:
                step(f"Desktop: cancel the draft and reopen existing note {marker}")
                press(form.locator(".rv-head .x"), False)
            else:
                step(f"Desktop: submit the single marked note {marker}")
                press(form.locator(".save"), False)
            expect(form).to_be_hidden()
            number = read_saved(a, dialog, option, note, author, False)
            if existing_marker and number != first_number:
                raise AssertionError("review number changed between opening draft and reading again")
            step(f"Desktop: verified {number}, stored selector and original college quote")
            step("Desktop: reload, reopen the filter and read the persisted note")
            a.reload(wait_until="domcontentloaded")
            dialog, option = open_filters(a, False)
            if read_saved(a, dialog, option, note, author, False) != number:
                raise AssertionError("review number changed after reload")

            step("Mobile: reopen the saved college note while the filter is expanded")
            b = join(mobile, config, None if existing_marker else f"QA手机-{marker}", True)
            dialog, option = open_filters(b, True)
            if read_saved(b, dialog, option, note, author, True) != number:
                raise AssertionError("reviewer contexts disagree about the review number")
            # A fresh page closes the read-only thread and its list.
            b.reload(wait_until="domcontentloaded")
            dialog, option = open_filters(b, True)
            step("Mobile: touch-pick the college, enter Chinese and cancel the draft")
            form = start_note(b, dialog, option, COLLEGE, True)
            type_note(b, form, "手机端中文输入检查，取消保存。", True)
            press(form.locator(".rv-head .x"), True)
            expect(form).to_be_hidden()
            expect(option).to_have_attribute("aria-checked", "false")
            press(dialog.get_by_role("button", name="取消", exact=True), True)
            expect(dialog).to_be_hidden()
            step("Mobile: open the publish dialog and review its article option")
            check_publish(b, True)
        finally:
            browser.close()
    outcome = "existing note verified without saving" if existing_marker else "single marked note saved"
    print(f"PASS {marker} (desktop, mobile, two dialogs, exact target, Chinese input, {outcome})", flush=True)


def validated_marker(value):
    if not re.fullmatch(r"[0-9a-fA-F]{12}", value):
        raise argparse.ArgumentTypeError("expected a 12-character hexadecimal QA marker")
    return value.lower()


if __name__ == "__main__":
    for variable in ("DEBUG", "PWDEBUG"):
        os.environ.pop(variable, None)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe", action="store_true")
    mode.add_argument("--existing-marker", type=validated_marker, metavar="MARKER")
    args = parser.parse_args()
    try:
        verify(args.probe, args.existing_marker)
    except Exception as error:
        # Playwright exceptions and call logs may include the private invite.
        detail = str(error) if isinstance(error, InputError) else type(error).__name__
        here = Path(__file__).resolve().parent
        frames = [f"{Path(frame.filename).name}:{frame.name}:{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__) if Path(frame.filename).resolve().parent == here]
        print(f"FAIL [{current_step}] {detail} ({' > '.join(frames)})", file=sys.stderr, flush=True)
        sys.exit(1)
