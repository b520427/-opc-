"""Check the guided team invitation with mobile Chromium.

Run this file with REVIEW_TEAM_URL set to the private guided invitation.
Set REVIEW_APP_ORIGIN when the app is not one port below the control origin.
Only fixed step names and the public QA nickname are printed.
"""
import os
import re
import sys
from urllib.parse import parse_qs, urljoin, urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from test_team_review import InputError, check_front, harness, home_search, origin, tool


current_step = "Validating the guided invitation"


def step(label):
    global current_step
    current_step = label
    print(label, flush=True)


def configuration():
    link = os.environ.get("REVIEW_TEAM_URL", "")
    invitation = urlsplit(link)
    if invitation.path != "/team/join" or not parse_qs(invitation.query).get("t"):
        raise InputError("set REVIEW_TEAM_URL to the full guided invitation")
    control = origin(link)
    app = os.environ.get("REVIEW_APP_ORIGIN")
    if not app:
        if not invitation.port or invitation.port <= 1:
            raise InputError("set REVIEW_APP_ORIGIN for a nonstandard port pair")
        host = invitation.hostname
        if ":" in host:
            host = f"[{host}]"
        app = f"{invitation.scheme}://{host}:{invitation.port - 1}"
    app = origin(app)
    if app == control:
        raise InputError("the two review origins must differ")
    return link, control, app


def verify():
    link, control, app = configuration()
    ready = app + "/team/ready"
    name = "QA手机-" + uuid4().hex[:12]
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            context = browser.new_context(**pw.devices["Pixel 7"], locale="zh-CN")
            context.set_default_timeout(17000)
            expect.set_options(timeout=17000)
            page = context.new_page()
            step("Opening the invitation and checking the ready page")
            page.goto(link, wait_until="domcontentloaded")
            expect(page).to_have_url(ready)
            expect(page.get_by_role("heading", name="加入团队评审", exact=True)).to_be_visible()

            step("Saving the mobile reviewer nickname inside the settings frame")
            settings = page.locator('iframe[title="评审个人设置"]')
            expect(settings).to_have_attribute("src", control + "/__ph/ui#chat")
            frame = page.frame_locator('iframe[title="评审个人设置"]')
            panel = frame.get_by_test_id("reviewer-panel")
            panel.get_by_test_id("reviewer-name").fill(name)
            panel.get_by_test_id("reviewer-save").tap()
            expect(panel.get_by_test_id("reviewer-me")).to_have_text(name)
            expect(panel.locator(".who .muted")).to_contain_text(re.compile("reviewer|评审", re.I))

            step("Reloading the ready page and checking the saved nickname")
            page.reload(wait_until="domcontentloaded")
            expect(panel.get_by_test_id("reviewer-me")).to_have_text(name)

            step("Entering the front end and switching the feed by touch")
            enter = page.get_by_role("link", name="进入前端评审", exact=True)
            app_url = urljoin(ready, enter.get_attribute("href"))
            if origin(app_url) != app:
                raise RuntimeError("unexpected front-end origin")
            enter.tap()
            expect(page).to_have_url(app_url)
            anchor = home_search(page)
            check_front(page, mobile=True)

            step("Selecting a front-end element with the mobile review tool")
            anchor.scroll_into_view_if_needed()
            tool(page, "pick").tap()
            expect(harness(page).locator(".catcher")).to_be_visible()
            bounds = anchor.bounding_box()
            if not bounds:
                raise RuntimeError("the home search control has no selectable area")
            page.touchscreen.tap(bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2)
            comment = harness(page).get_by_test_id("pick-comment")
            expect(comment).to_be_visible()
            comment.tap()
            expect(harness(page).get_by_test_id("review-comment")).to_be_editable()
        finally:
            browser.close()
    print(f"PASS {name} (guided invitation, saved nickname, mobile feed and element selection)", flush=True)


if __name__ == "__main__":
    for variable in ("DEBUG", "PWDEBUG"):
        os.environ.pop(variable, None)
    try:
        verify()
    except Exception as error:
        detail = str(error) if isinstance(error, InputError) else type(error).__name__
        print(f"FAIL [{current_step}] {detail}", file=sys.stderr, flush=True)
        sys.exit(1)
