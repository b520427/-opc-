"""Exercise the publishing, messaging, responsive header and input changes in isolated browsers.

Run with a staged HTML path, an application URL, or NOV25_APP_URL.
Set REVIEW_TEAM_URL for the gated site. Each context opens the guided invitation first.
Optional REVIEW_BASIC_USER and REVIEW_BASIC_PASSWORD apply only to the selected origins.
Use --screens DIR for screenshots. No reviewer account or review note is created.
"""
import argparse
import os
import random
import re
import struct
import sys
import traceback
import zlib
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from test_team_review import origin, page_for, press as activate


ROOT = Path(__file__).resolve().parents[3]
APP = "#jz-pocket-062"
TITLE = "封面验收作品"
EDITED = "封面验收作品第二版"
LEGACY = "历史样例型作品"
DAY_ONE = datetime.fromisoformat("2026-11-24T23:58:00+08:00")
DAY_TWO = datetime.fromisoformat("2026-11-25T09:07:00+08:00")
COLORS = ((218, 31, 80), (18, 163, 115))


def sample_png(name, colors, detailed=False):
    """Two identifiable color markers remain visible after a noisy image is resized or recompressed."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    if detailed:
        width = height = 760
        noise = random.Random(407)
        rows = []
        for y in range(height):
            row = bytearray(noise.randbytes(width * 3))
            if abs(y - height // 2) < 50:
                for x, color in zip((width // 4, width * 3 // 4), colors):
                    row[(x - 40) * 3:(x + 40) * 3] = bytes(color) * 80
            rows.append(b"\0" + row)
        raw = b"".join(rows)
    else:
        width, height = 64, 32
        raw = (b"\0" + bytes(colors[0]) * 32 + bytes(colors[1]) * 32) * height
    header = struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)
    payload = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    return {"name": name, "mimeType": "image/png", "buffer": payload}


def matches_art(image, colors):
    expect(image).to_be_visible()
    actual = image.evaluate("""async img => {
        await img.decode();
        const canvas = document.createElement('canvas');
        canvas.width = 64; canvas.height = 32;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(img, 0, 0, 64, 32);
        return [16, 48].map(x => [...ctx.getImageData(x, 16, 1, 1).data].slice(0, 3));
    }""")
    assert all(abs(expected - got) <= 12 for band, sample in zip(colors, actual)
               for expected, got in zip(band, sample)), f"Wrong image bands: expected {colors}, received {actual}"


def action(page, mobile, name, value=None):
    selector = f'button[data-act="{name}"]'
    if value is not None:
        selector += f'[data-id="{value}"]'
    press(page.locator(f"{APP} {selector}:visible").first, mobile)


def press(locator, mobile):
    try:
        activate(locator, mobile)
    except Exception:
        # Only tag names, app-defined control ids and numbers; never print text, URLs or attributes such as href.
        if locator.count() == 1:
            hit = locator.evaluate("""el => {
                const box = el.getBoundingClientRect(), x=box.left+box.width/2, y=box.top+box.height/2;
                let target = document.elementFromPoint(x,y), layers=[];
                while(target) {
                    layers.push(target.localName);
                    const next = target.shadowRoot?.elementFromPoint(x,y);
                    if (!next || next===target) break;
                    target=next;
                }
                return {button:el.localName, action:el.dataset.act||'', type:el.type||'',
                    x:Math.round(x), y:Math.round(y), centerHit:layers};
            }""", timeout=1500)
            print("Control hit test:", hit, flush=True)
        raise


def route(page, name):
    expect(page.locator(APP)).to_have_attribute("data-page", name)


def capture(page, directory, name):
    if directory:
        page.screenshot(path=directory / f"{name}.png", animations="disabled")


def centered_hit(control):
    expect(control).to_be_visible()
    result = control.evaluate("""el => {
        const r=el.getBoundingClientRect(), x=r.left+r.width/2, y=r.top+r.height/2;
        const found=document.elementFromPoint(x,y);
        return {ok:!!found && el.contains(found), hit:found?.localName,
                x:Math.round(x), y:Math.round(y), action:el.dataset.act};
    }""")
    assert result["ok"], f"Control center is covered: {result}"


def shell(page, mobile, screens, label):
    def four_tabs():
        dock = page.locator(f"{APP} .dock")
        prev = None
        for index, (name, heading) in enumerate((("home", "首页"), ("discover", "作品广场"),
                                                  ("forum", "校园论坛"), ("mine", "个人中心"))):
            press(dock.locator(f'button[data-act=tab][data-id="{index}"]'), mobile)
            route(page, name)
            main = page.locator("main")
            page_title = main.get_by_role("heading", name=heading, exact=True, level=1)
            expect(page_title).to_have_count(1)
            hidden_title = page_title.evaluate("""el => {
                const style = getComputedStyle(el), box = el.getBoundingClientRect();
                return style.clipPath === 'inset(50%)' && box.width <= 1 && box.height <= 1;
            }""")
            assert hidden_title, f"{name} still displays the title that navigation already identifies"
            expect(main.locator(".planet-brand,.dir-brand,.com-brand,header .logomark")).to_have_count(0)
            expect(main.get_by_text(re.compile(r"校园\s*AI\s*创作社区"))).to_have_count(0)
            header = main.locator("header").first
            assert 0 <= header.bounding_box()["height"] <= 58, f"{name} heading still reserves extra space"
            if name == "mine":
                assert header.bounding_box()["height"] <= 1, "Profile still reserves a separate title row"
                centered_hit(main.locator(".com-profile-settings"))
            assert main.evaluate("m => m.scrollWidth<=m.clientWidth+1")
            if name in ("home", "discover"):
                search, bell = header.locator(".planet-search"), header.locator(".planet-notification")
                for button in (search, bell):
                    centered_hit(button)
                s, b = search.bounding_box(), bell.bounding_box()
                assert s["x"]+s["width"] <= b["x"]+1 and min(s["y"]+s["height"], b["y"]+b["height"]) > max(s["y"], b["y"])
            buttons = dock.locator("button.dockbtn")
            expect(buttons).to_have_count(5)
            for button in buttons.all():
                centered_hit(button)
            bounds = dock.bounding_box()
            if prev is not None:
                assert all(abs(bounds[key]-prev[key]) <= 2 for key in ("x", "y", "height", "width")), f"Dock moved on {name}"
            prev = bounds
            capture(page, screens, f"{label}-{name}-header-{page.viewport_size['width']}")

    four_tabs()
    if mobile:
        page.set_viewport_size({"width": 320, "height": 568})
        four_tabs()
    open_global_publish(page, mobile)


def focus_field(field, mobile):
    # Compare canvas-free computed styles before and after a real click/tap. Some input
    # wrappers have a permanent decorative shadow; an added focus ring is a regression.
    style = """el => {
        const box = el.closest('.searchform, .ac-password-field > div, .com-compose .field') || el;
        return [el, box].map(n => {
            const s=getComputedStyle(n);
            return {outline:s.outlineStyle, width:s.outlineWidth, shadow:s.boxShadow,
                    border:s.borderColor, background:s.backgroundColor};
        });
    }"""
    field.evaluate("el => el.blur()")
    before = field.evaluate(style)
    press(field, mobile)
    expect(field).to_be_focused()
    after = field.evaluate(style)
    for old, new in zip(before, after):
        assert new["outline"] in ("none", "hidden") or new["width"] == "0px", f"Text input focus has an outline: {new}"
        assert new["shadow"] in ("none", old["shadow"]), f"Text input received an extra focus ring: {new}"
    return before, after


def inputs(page, mobile, screens, label):
    action(page, mobile, "global-search")
    route(page, "search")
    query = page.locator("main [name=q]")
    focus_field(query, mobile)
    query.fill("地学")
    page.keyboard.press("Tab")
    focused = page.locator("main button:focus")
    expect(focused).to_be_visible()
    assert focused.evaluate("""el => {
        const s=getComputedStyle(el);
        return el.matches(':focus-visible') && (s.outlineWidth!=='0px' || s.boxShadow!=='none');
    }"""), "Keyboard-focused button has no visible indicator"
    form = open_global_publish(page, mobile)
    for name in ("title", "url", "desc"):
        focus_field(form.locator(f"[name={name}]"), mobile)
    capture(page, screens, label + "-publish-focus")
    action(page, mobile, "tab", "3")
    action(page, mobile, "profile")
    details = page.locator("main form[data-form=profile]")
    for name in ("name", "bio"):
        focus_field(details.locator(f"[name={name}]"), mobile)
    action(page, mobile, "back")
    action(page, mobile, "settings")
    action(page, mobile, "password")
    focus_field(page.locator("main input[name=next]"), mobile)
    action(page, mobile, "compose-menu")
    sheet = page.get_by_role("dialog", name="发布", exact=True)
    press(sheet.get_by_role("button", name="写文章"), mobile)
    article = page.locator("main form[data-form=forum-post]")
    for name in ("title", "text"):
        focus_field(article.locator(f"[name={name}]"), mobile)


def check_inputs(form):
    for name in ("license", "limits", "consent", "sample", "expected"):
        expect(form.locator(f'[name="{name}"]')).to_have_count(0)
    expect(form.get_by_text(re.compile("复用许可|已知限制|允许导师导出|脱敏输入样例|预期输出"))).to_have_count(0)
    expect(form.locator('select[name=art], [data-act=default-cover], [data-choice=art]')).to_have_count(0)
    expect(form.get_by_text("使用内置封面", exact=True)).to_have_count(0)


def submit(form, mobile):
    press(form.locator('button[type="submit"]'), mobile)


def expect_rejected(page, form, mobile, field):
    button = form.locator('button[type="submit"]')
    if button.is_enabled():
        submit(form, mobile)
    route(page, "publish")
    # Accept either native form validation, an explained error, or an unavailable submit button.
    assert (button.is_disabled() or not field.evaluate("el => el.validity.valid")
            or bool(form.get_by_role("alert").inner_text().strip())), "No visible rejection of invalid form"


def open_global_publish(page, mobile):
    action(page, mobile, "compose-menu")
    sheet = page.get_by_role("dialog", name="发布", exact=True)
    expect(sheet.get_by_role("button", name="写文章")).to_be_visible()
    press(sheet.get_by_role("button", name="发布作品"), mobile)
    route(page, "publish")
    return page.locator("main form[data-form=publish]")


def reopen_work(page, mobile, title):
    action(page, mobile, "tab", "3")
    route(page, "mine")
    button = page.get_by_role("button", name=f"查看{title}", exact=True)
    expect(button).to_have_count(1)
    press(button, mobile)
    route(page, "detail")
    expect(page.locator("main .detailtitle h2")).to_have_text(title)


def upload(form, name, colors, detailed=False):
    field = form.locator('input[type=file][name=upload]')
    field.set_input_files(sample_png(name, colors, detailed))
    preview = form.locator("#jz-cover-preview")
    expect(preview).to_have_attribute("src", re.compile(r"^data:image/"))
    expect(form.locator('button[type="submit"]')).to_be_enabled()
    matches_art(preview, colors)


def check_failed_save(page, form, mobile, colors):
    # Fault injection lasts for one application save; the next real click retries ordinary storage.
    before = page.evaluate("""() => {
        const key = 'jianz.workspace.v1', original = Storage.prototype.setItem;
        const before = localStorage.getItem(key);
        Storage.prototype.setItem = function(name, value) {
            if (this !== localStorage || name !== key) return original.call(this, name, value);
            Storage.prototype.setItem = original;
            throw new DOMException('Simulated storage limit', 'QuotaExceededError');
        };
        return before;
    }""")
    title = form.locator("[name=title]").input_value()
    submit(form, mobile)
    expect(form.get_by_role("alert")).to_contain_text("保存失败")
    expect(form.locator("[name=title]")).to_have_value(title)
    matches_art(form.locator("#jz-cover-preview"), colors)
    assert page.evaluate("localStorage.getItem('jianz.workspace.v1')") == before


def publishing(page, mobile, screens, label):
    form = open_global_publish(page, mobile)
    check_inputs(form)
    for name, value in {"title": TITLE, "short": "识别双色封面", "desc": "用户提交的图片应显示在作品和编辑器内。",
                        "url": "https://example.com/work"}.items():
        form.locator(f'[name="{name}"]').fill(value)
    file_input = form.locator('input[type=file][name=upload]')
    expect_rejected(page, form, mobile, file_input)
    for filename, mime, payload, reason in (
        ("bad.txt", "text/plain", b"wrong type", r"格式|JPG"),
        ("broken.png", "image/png", b"this is not an image", r"读取|损坏|解码"),
        ("too-large.png", "image/png", bytes(8 * 1024 * 1024 + 1), r"8\s*MB"),
    ):
        file_input.set_input_files({"name": filename, "mimeType": mime, "buffer": payload})
        expect(form.get_by_role("alert")).to_contain_text(re.compile(reason))
        expect(form.locator("#jz-cover-preview")).to_be_hidden()
        expect_rejected(page, form, mobile, file_input)
    upload(form, "first.png", COLORS)
    url = form.locator("[name=url]")
    for invalid in ("", "http://example.com/work"):
        url.fill(invalid)
        expect_rejected(page, form, mobile, url)
    url.fill("https://example.com/work")
    capture(page, screens, label + "-publish")
    check_failed_save(page, form, mobile, COLORS)
    submit(form, mobile)
    route(page, "detail")
    expect(page.locator("main .detailtitle h2")).to_have_text(TITLE)
    detail_image = page.locator(".pr-detail-cover img")
    matches_art(detail_image, COLORS)

    page.reload(wait_until="domcontentloaded")
    reopen_work(page, mobile, TITLE)
    matches_art(detail_image, COLORS)
    action(page, mobile, "edit-work")
    edit = page.locator("main form[data-form=edit-work]")
    check_inputs(edit)
    matches_art(edit.locator("#jz-cover-preview"), COLORS)
    edit.locator("[name=title]").fill(EDITED)
    submit(edit, mobile)
    route(page, "detail")
    matches_art(detail_image, COLORS)
    action(page, mobile, "edit-work")
    upload(edit, "second-detailed.png", COLORS[::-1], detailed=True)
    check_failed_save(page, edit, mobile, COLORS[::-1])
    submit(edit, mobile)
    route(page, "detail")
    page.reload(wait_until="domcontentloaded")
    reopen_work(page, mobile, EDITED)
    matches_art(detail_image, COLORS[::-1])
    capture(page, screens, label + "-published")


def check_badge(peer, role):
    mark = peer.get_by_role("img", name=f"{role}认证", exact=True)
    expect(mark).to_be_visible()
    result = mark.evaluate("""el => {
        const previous = el.previousElementSibling, icon = el.querySelector('svg');
        if (!previous || !icon || !previous.textContent.trim()) return false;
        const n = previous.getBoundingClientRect(), m = icon.getBoundingClientRect();
        const [r, g, b] = getComputedStyle(el).color.match(/\\d+/g).map(Number);
        return b > r && b > g && m.width > 0 && m.left >= n.right-1 && m.left-n.right <= 12
            && Math.min(n.bottom, m.bottom) > Math.max(n.top, m.top);
    }""")
    assert result, f"{role} badge is not shown in blue next to the peer name"


def narrow_chat(page, form, screens):
    for number in range(12):
        form.locator("[name=text]").fill(f"第 {number + 1} 条跟进消息，请核对校内作品试用反馈。")
        submit(form, True)
    page.set_viewport_size({"width": 320, "height": 425})
    transcript = page.locator("main .ac-talk-scroll")
    assert transcript.evaluate("el => el.scrollHeight > el.clientHeight"), "Expected overflowing transcript"
    entry = form.locator("[name=text]")
    press(entry, True)
    expect(entry).to_be_focused()
    bottom = """() => { const el=document.querySelector('main .ac-talk-scroll');
        return el.scrollHeight - el.scrollTop - el.clientHeight <= 2; }"""
    page.wait_for_function(bottom)
    one_line = entry.bounding_box()["height"]
    for line in ("第一行", "第二行", "第三行", "第四行"):
        if entry.input_value():
            entry.press("Enter")
        page.keyboard.insert_text(line)
        page.wait_for_function(bottom)
    assert entry.bounding_box()["height"] > one_line + 12, "The 4-line chat draft did not expand"
    capture(page, screens, "mobile-compact-four-lines")
    entry.fill("窄屏最终回执")
    for phase in ("focus", "send"):
        if phase == "send":
            submit(form, True)
            expect(transcript.locator(".ac-turn").last).to_contain_text("窄屏最终回执")
        for view in (page.locator("main header"), entry, form.locator("button[type=submit]")):
            rect = view.bounding_box()
            assert (rect and rect["x"] >= -1 and rect["y"] >= -1 and
                    rect["x"] + rect["width"] <= 321 and rect["y"] + rect["height"] <= 426), (
                        f"Chat {phase} at 320x425 moved header or composer outside viewport: {rect}")
        capture(page, screens, "mobile-compact-" + phase)


def messaging(page, mobile, screens, label):
    page.clock.set_fixed_time(DAY_ONE)
    action(page, mobile, "inbox")
    route(page, "inbox")
    rows = page.locator("main button[data-act=dm]")
    teacher = page.locator("main button[data-act=dm][data-id=teacher]")
    studio = page.locator("main button[data-act=dm][data-id=lab]")
    for row, role in ((teacher, "高校"), (studio, "企业")):
        check_badge(row, role)
        expect(row.get_by_text("时间未记录", exact=True)).to_be_visible()
        expect(row.locator("time")).to_have_count(0)
        expect(row.get_by_role("img", name="未读")).to_be_visible()
    press(studio, mobile)
    route(page, "chat")
    check_badge(page.locator("main header"), "企业")
    expect(page.get_by_text("历史消息 · 时间未记录", exact=True)).to_be_visible()
    expect(page.locator("main .bubbles time")).to_have_count(0)
    form = page.locator("main form[data-form=message]")
    for when, message in ((DAY_ONE, "昨天的试用反馈"), (DAY_TWO, "今天已核对作品封面")):
        page.clock.set_fixed_time(when)
        form.locator("[name=text]").fill(message)
        submit(form, mobile)
        turn = page.locator("main .ac-turn").filter(has_text=message)
        expect(turn).to_have_count(1)
        timestamp = turn.locator("time")
        expect(timestamp).to_have_text(when.strftime("%H:%M"))
        assert datetime.fromisoformat(timestamp.get_attribute("datetime").replace("Z", "+00:00")) == when
    expect(page.locator("main .ac-day")).to_have_text(["历史消息 · 时间未记录", "昨天", "今天"])
    capture(page, screens, label + "-chat")
    action(page, mobile, "back")
    route(page, "inbox")
    expect(rows.first).to_have_attribute("data-id", "lab")
    expect(studio).to_contain_text("今天已核对作品封面")
    expect(studio.locator("time")).to_have_text("09:07")
    expect(studio.get_by_role("img", name="未读")).to_have_count(0)
    expect(teacher.get_by_role("img", name="未读")).to_be_visible()
    capture(page, screens, label + "-inbox")
    page.reload(wait_until="domcontentloaded")
    action(page, mobile, "tab", "2")
    action(page, mobile, "forum-tab", "messages")
    expect(rows.first).to_have_attribute("data-id", "lab")
    expect(studio.locator("time")).to_have_text("09:07")
    press(studio, mobile)
    expect(page.locator("main .ac-day")).to_have_text(["历史消息 · 时间未记录", "昨天", "今天"])
    field = form.locator("textarea[name=text]")
    send = form.locator("button[type=submit]")
    expect(send).to_be_disabled()
    focus_field(field, mobile)
    field.fill("  ")
    expect(send).to_be_disabled()
    field.fill("第一行")
    field.press("End")
    field.press("Enter")
    page.keyboard.insert_text("第二行")
    expect(field).to_have_value("第一行\n第二行")
    expect(send).to_be_enabled()
    before = page.locator(".ac-turn.out").count()
    field.press("Control+Enter")
    expect(page.locator(".ac-turn.out")).to_have_count(before + 1)
    expect(page.locator(".ac-turn.out").last.locator(".bubble")).to_contain_text("第一行\n第二行")
    # Chromium emits actual compositionstart/end for the IME pre-edit, followed by a committed value.
    press(field, mobile)
    cdp = page.context.new_cdp_session(page)
    try:
        cdp.send("Input.imeSetComposition", {"text": "输入法", "selectionStart": 3, "selectionEnd": 3})
        expect(send).to_be_disabled()
        field.press("Control+Enter")
        expect(page.locator(".ac-turn.out")).to_have_count(before + 1)
        cdp.send("Input.insertText", {"text": "输入法"})
    finally:
        cdp.detach()
    expect(send).to_be_enabled()
    submit(form, mobile)
    expect(page.locator(".ac-turn.out")).to_have_count(before + 2)
    if mobile:
        narrow_chat(page, form, screens)


def profile(page, mobile, screens, label):
    action(page, mobile, "tab", "3")
    route(page, "mine")
    shortcuts = page.locator("main .profile-shortcuts")
    expect(shortcuts.get_by_role("button", name=re.compile("发布"))).to_have_count(0)
    for name in ("导师候选夹", "身份认证", "我的私信"):
        expect(shortcuts.get_by_role("button", name=re.compile(name))).to_be_visible()
    capture(page, screens, label + "-profile")
    open_global_publish(page, mobile)


def legacy(page, mobile, screens, label):
    # This single fixture models an existing installation predating mandatory URLs and covers.
    # Exercise the restoration and editing paths through the normal profile UI.
    page.evaluate("""() => localStorage.setItem('jianz.workspace.v1', JSON.stringify({
        version: 1, own: [{id:'work-legacy', author:'me', title:'历史样例型作品', short:'历史摘要',
        desc:'历史介绍', date:'2026-11-23', art:'field', college:'信息工程学院', type:'网页', tags:[],
        url:'', sample:'历史样例', expected:'历史预期', license:'作者保留许可', limits:'历史限制'}]
    }))""")
    page.reload(wait_until="domcontentloaded")
    reopen_work(page, mobile, LEGACY)
    action(page, mobile, "edit-work")
    edit = page.locator("main form[data-form=edit-work]")
    check_inputs(edit)
    expect(edit.locator("[name=url]")).to_have_value("")
    edit.locator("[name=short]").fill("修改过的历史摘要")
    submit(edit, mobile)
    route(page, "edit-work")
    expect(edit.get_by_role("alert")).to_contain_text("封面")
    upload(edit, "legacy.png", COLORS)
    submit(edit, mobile)
    route(page, "detail")
    page.reload(wait_until="domcontentloaded")
    reopen_work(page, mobile, LEGACY)
    expect(page.locator(".detailtitle")).to_contain_text("修改过的历史摘要")
    matches_art(page.locator(".pr-detail-cover img"), COLORS)
    saved = page.evaluate("JSON.parse(localStorage.getItem('jianz.workspace.v1')).own[0]")
    for name, value in {"sample": "历史样例", "expected": "历史预期", "license": "作者保留许可", "limits": "历史限制"}.items():
        assert saved[name] == value, f"Editing dropped historical {name}"


SCENARIOS = {"shell": shell, "inputs": inputs, "messages": messaging, "profile": profile, "publish": publishing, "legacy": legacy}


def verify(target, scenarios, screens):
    url = target if urlsplit(target).scheme in ("http", "https", "file") else Path(target).resolve(strict=True).as_uri()
    remote = urlsplit(url).scheme != "file"
    invite = os.getenv("REVIEW_TEAM_URL") if remote else None
    origins = {origin(url)} if remote else set()
    if invite:
        parts = urlsplit(invite)
        if parts.path != "/team/join" or not parse_qs(parts.query).get("t"):
            raise ValueError("Set REVIEW_TEAM_URL to the guided team invitation")
        origins.add(origin(invite))
    user, password = os.getenv("REVIEW_BASIC_USER"), os.getenv("REVIEW_BASIC_PASSWORD")
    if bool(user) != bool(password):
        raise ValueError("Set both Basic credentials, or neither")
    if screens:
        screens.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for label, device in (("desktop", {"viewport": {"width": 1366, "height": 880}}),
                                  ("mobile", pw.devices["Pixel 7"])):
                mobile = label == "mobile"
                for name in scenarios:
                    print(f"RUN {label} {name}", flush=True)
                    context = browser.new_context(**device, locale="zh-CN", timezone_id="Asia/Shanghai", reduced_motion="reduce")
                    try:
                        page = page_for(context, origins, user, password) if user and remote else context.new_page()
                        errors = []
                        page.set_default_timeout(8000)
                        if invite:
                            page.goto(invite, wait_until="domcontentloaded")
                            if origin(page.url) != origin(url) or urlsplit(page.url).path != "/team/ready":
                                raise RuntimeError("Guided invitation did not open the expected ready page")
                        page.on("pageerror", lambda ex: errors.append(type(ex).__name__))
                        page.goto(url, wait_until="domcontentloaded")
                        route(page, "home")
                        SCENARIOS[name](page, mobile, screens, label)
                        assert not errors, f"Uncaught page errors: {errors}"
                    except Exception as exc:
                        calls = [f"{f.name}:{f.lineno}" for f in traceback.extract_tb(exc.__traceback__)
                                 if Path(f.filename).resolve() == Path(__file__).resolve()]
                        print("Failed application step:", " > ".join(calls), flush=True)
                        if screens and page.locator(APP).count():
                            capture(page, screens, f"failed-{label}-{name}")
                        raise
                    finally:
                        context.close()
                    print(f"PASS {label} {name}", flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", default=os.getenv("NOV25_APP_URL") or str(ROOT / "灵感星球-首页预览.html"))
    parser.add_argument("--only", nargs="+", choices=SCENARIOS, default=list(SCENARIOS))
    parser.add_argument("--screens", type=Path)
    args = parser.parse_args()
    for variable in ("DEBUG", "PWDEBUG"):
        os.environ.pop(variable, None)
    try:
        verify(args.target, args.only, args.screens)
    except Exception as exc:
        # A Playwright navigation traceback can contain a complete private invitation URL.
        if not os.getenv("REVIEW_TEAM_URL"):
            raise
        print(f"FAIL {type(exc).__name__} at the last printed scenario", file=sys.stderr)
        sys.exit(1)
