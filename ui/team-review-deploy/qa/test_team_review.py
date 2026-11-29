"""Two independent reviewers exercise the deployed site through the official browser UI.

Set REVIEW_URL to the full team invite link. For HTTP Basic authentication set
REVIEW_BASIC_USER and REVIEW_BASIC_PASSWORD. REVIEW_APP_ORIGIN defaults to the
same host and scheme, one port below the control port. Run with Python Playwright
and Chromium installed. Output deliberately omits URLs, credentials and page bodies.
"""
import os
import re
import sys
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


class InputError(Exception):
    """Contains only fixed help text suitable for display alongside secrets."""


def origin(url):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
        raise InputError("a team URL must use HTTP or HTTPS and omit embedded credentials")
    host = parts.hostname
    if ":" in host:
        host = f"[{host}]"
    suffix = "" if parts.port in (None, 443 if parts.scheme == "https" else 80) else f":{parts.port}"
    return f"{parts.scheme}://{host}{suffix}"


def configuration():
    link = os.environ.get("REVIEW_URL", "")
    invite = urlsplit(link)
    if invite.path != "/__ph/join" or not parse_qs(invite.query).get("t"):
        raise InputError("REVIEW_URL must contain the team invitation")
    control = origin(link)
    app = os.environ.get("REVIEW_APP_ORIGIN")
    if not app:
        if not invite.port or invite.port <= 1:
            raise InputError("set REVIEW_APP_ORIGIN for a nonstandard port pair")
        host = invite.hostname
        app = f"{invite.scheme}://{'[' + host + ']' if ':' in host else host}:{invite.port - 1}"
    app = origin(app)
    if app == control:
        raise InputError("the two review origins must differ")
    user, password = os.getenv("REVIEW_BASIC_USER"), os.getenv("REVIEW_BASIC_PASSWORD")
    if bool(user) != bool(password):
        raise InputError("set both REVIEW_BASIC_USER and REVIEW_BASIC_PASSWORD")
    return link, control, app, user, password


def page_for(context, origins, user, password):
    page = context.new_page()
    if not user:
        return page
    # Chromium negotiates HTTP Basic normally, but supplies the shared team
    # credential only to an actual Basic challenge from these two origins.
    session = context.new_cdp_session(page)
    answered = set()

    def respond(event):
        challenge = event["authChallenge"]
        rid = event["requestId"]
        match = (challenge.get("source") == "Server" and challenge["scheme"].lower() == "basic"
                 and origin(challenge["origin"]) in origins and rid not in answered)
        response = {"response": "CancelAuth"}
        if match:
            answered.add(rid)
            response = {"response": "ProvideCredentials", "username": user, "password": password}
        session.send("Fetch.continueWithAuth", {"requestId": rid, "authChallengeResponse": response})

    session.on("Fetch.authRequired", respond)
    session.on("Fetch.requestPaused", lambda e: session.send("Fetch.continueRequest", {"requestId": e["requestId"]}))
    session.send("Fetch.enable", {"patterns": [{"urlPattern": f"{o}/*"} for o in origins], "handleAuthRequests": True})
    return page


def milestone(text):
    global current_step
    current_step = text
    print(text, flush=True)


def press(locator, mobile):
    if mobile:
        locator.tap()
    else:
        locator.click()


def harness(page):
    return page.locator("page-harness-root")


def tool(page, action):
    return harness(page).locator(f'.bar button[data-act="{action}"]')


def home_search(page):
    # The home page keeps a heading for assistive technology; the real, visible
    # search control is a reliable picker target on both pointer and touch layouts.
    expect(page.get_by_role("heading", name="首页", exact=True, level=1)).to_have_count(1)
    anchor = page.locator('main .planet-header [data-act="global-search"]')
    expect(anchor).to_be_visible()
    return anchor


def join(context, config, name, mobile):
    link, control, app, user, password = config
    origins = {control, app}
    page = page_for(context, origins, user, password)
    page.goto(link, wait_until="domcontentloaded")
    if origin(page.url) != app:
        raise RuntimeError("the invitation did not open the expected app")
    home_search(page)
    if name is not None:
        # In 0.1.14 --no-agent hides the embedded panel; its official standalone
        # control UI is where unnamed reviewers can enter their display name.
        panel = page_for(context, origins, user, password)
        panel.goto(f"{control}/__ph/ui#chat", wait_until="domcontentloaded")
        reviewer = panel.get_by_test_id("reviewer-panel")
        reviewer.get_by_test_id("reviewer-name").fill(name)
        press(reviewer.get_by_test_id("reviewer-save"), mobile)
        expect(reviewer.get_by_test_id("reviewer-me")).to_have_text(name)
        expect(reviewer.locator(".who .muted")).to_contain_text(re.compile("reviewer|评审", re.I))
        panel.close()
        page.reload(wait_until="domcontentloaded")
    expect(tool(page, "pick")).to_be_enabled()
    expect(tool(page, "review")).to_be_visible()
    for action in ("chat", "artifacts", "eye"):
        expect(tool(page, action)).to_be_hidden()
    return page


def check_front(page, mobile):
    app = page.locator("#jz-pocket-062")
    latest = app.locator('[data-act="home-mode"][data-id="new"]')
    press(latest, mobile)
    expect(latest).to_have_attribute("aria-pressed", "true")
    expect(app.locator(".release-line").first).to_be_visible()
    recommended = app.locator('[data-act="home-mode"][data-id="hot"]')
    press(recommended, mobile)
    expect(recommended).to_have_attribute("aria-pressed", "true")


def add_note(page, text):
    anchor = home_search(page)
    anchor.scroll_into_view_if_needed()
    tool(page, "pick").click()
    expect(harness(page).locator(".catcher")).to_be_visible()
    rect = anchor.bounding_box()
    x, y = rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2
    page.mouse.move(x, y)
    page.mouse.click(x, y)
    harness(page).get_by_test_id("pick-comment").click()
    harness(page).get_by_test_id("review-comment").fill(text)
    harness(page).locator(".rv-form .save").click()


def open_thread(page, note, mobile):
    root = harness(page)
    notes = root.locator(".rv-list")
    if not notes.is_visible():
        press(tool(page, "review"), mobile)
    row = notes.get_by_test_id("review-row").filter(has_text=note)
    expect(row).to_have_count(1)
    press(row, mobile)
    thread = root.locator(".rv-pop")
    expect(thread).to_contain_text(note)
    return thread


def verify():
    config = configuration()
    marker = datetime.now(timezone.utc).strftime("%y%m%d-%H%M%S") + "-" + uuid4().hex[:6]
    name_a, name_b = f"QA桌面-{marker}", f"QA手机-{marker}"
    note = f"[QA 自动回归 {marker}] 测试留言，请忽略。"
    reply = f"[QA 自动回归 {marker}] 手机端已核对。"
    print(f"QA run {marker}", flush=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            desktop = browser.new_context(viewport={"width": 1366, "height": 880}, locale="zh-CN")
            mobile = browser.new_context(**pw.devices["Pixel 7"], locale="zh-CN")
            for context in (desktop, mobile):
                context.set_default_timeout(17000)
            expect.set_options(timeout=17000)
            milestone("Checking the desktop reviewer join and role")
            a = join(desktop, config, name_a, False)
            milestone("Checking the mobile reviewer join and role")
            b = join(mobile, config, name_b, True)
            milestone("Checking front-end buttons by mouse and touch")
            check_front(a, False)
            check_front(b, True)
            milestone("Creating one marked desktop test note")
            add_note(a, note)
            milestone("Checking live note delivery and replying from mobile")
            b_thread = open_thread(b, note, True)
            expect(b_thread).to_contain_text(name_a)
            expect(b_thread.locator(".remove")).to_have_count(0)
            b_thread.get_by_test_id("review-reply").fill(reply)
            press(b_thread.locator(".rv-reply .send"), True)
            milestone("Checking the reply on desktop and resolving from mobile")
            a_thread = open_thread(a, note, False)
            expect(a_thread.locator(".rv-msg.reply").filter(has_text=reply)).to_contain_text(name_b)
            press(b_thread.locator("button.status"), True)
            expect(b_thread.locator(".rv-sev.done")).to_be_visible()
            expect(a_thread.locator(".rv-sev.done")).to_be_visible()
            milestone("Checking the resolved note and reply after reload")
            a.reload(wait_until="domcontentloaded")
            persisted = open_thread(a, note, False)
            expect(persisted.locator(".rv-sev.done")).to_be_visible()
            expect(persisted.locator(".rv-msg.reply").filter(has_text=reply)).to_contain_text(name_b)
        finally:
            browser.close()
    print(f"PASS {marker} (two reviewers, click/tap, live note, reply, resolution, reload)", flush=True)


if __name__ == "__main__":
    current_step = "Validating environment and starting Chromium"
    # Browser protocol/debug logging can include navigation URLs and auth material.
    for variable in ("DEBUG", "PWDEBUG"):
        os.environ.pop(variable, None)
    try:
        verify()
    except Exception as error:
        detail = str(error) if isinstance(error, InputError) else type(error).__name__
        print(f"FAIL [{current_step}] {detail}", file=sys.stderr, flush=True)
        sys.exit(1)
