"""Check navigation geometry on the served standalone preview with real Chrome input."""
import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


BASE = "http://127.0.0.1:8791/"
SIZES = [(438, 533), (320, 568), (390, 844), (430, 932)]


def stable(before, after, label):
    assert all(abs(a - b) <= 1 for a, b in zip(before, after)), (label, before, after)


def check(browser, url, width, height):
    page = browser.new_page(viewport={"width": width, "height": height}, has_touch=True,
                            is_mobile=True, device_scale_factor=1)
    page.set_default_timeout(4500)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    response = page.goto(url)
    preview_sha256 = hashlib.sha256(response.body()).hexdigest()
    page.evaluate("document.fonts.ready")
    app = page.locator("#jz-pocket-062")
    main = page.locator("main")
    dock = page.locator(".dockbtn")
    report = {"viewport": [width, height], "preview_sha256": preview_sha256, "peers": {}}
    page.evaluate("""() => {
      window.navBox = selector => {
        const node = document.querySelector(selector);
        if (!node) return null;
        const r = node.getBoundingClientRect();
        return [r.x, r.y, r.width, r.height].map(n => Math.round(n * 100) / 100);
      };
      window.navFrames = [];
      const app = document.querySelector('#jz-pocket-062');
      function sample() {
        navFrames.push({route:app.dataset.page, hidden:app.dataset.feedDock==='hidden',
          dock:navBox('.dockarea'), bottom:document.querySelector('main').getBoundingClientRect().bottom});
        if (navFrames.length > 240) navFrames.shift();
        requestAnimationFrame(sample);
      }
      requestAnimationFrame(sample);
    }""")

    def box(selector):
        return page.evaluate("s=>navBox(s)", selector)

    def tap_visible(selector):
        x, y, w, h = box(selector)
        assert 0 < y + h / 2 < height and 0 < x + w / 2 < width
        page.touchscreen.tap(x + w / 2, y + h / 2)

    def go(slot, name):
        dock.nth(slot).tap()
        expect(app).to_have_attribute("data-page", name)
        stable(initial, box(".dockarea"), name)

    def peers(selector, action, values):
        first = box(selector)
        positions = []
        for value in values:
            hit = f'button[data-act="{action}"][data-id="{value}"]'
            page.locator(hit).tap()
            expect(page.locator(hit)).to_have_attribute("aria-pressed", "true")
            positions.append(box(selector))
            stable(first, positions[-1], value)
        report["peers"][action] = positions

    initial = box(".dockarea")
    gap = 26 if width < 360 else 32
    stable([0, height - 65 - gap, width, 65 + gap], initial, "initial dock")
    nav = box(".dock")
    stable([0, height - gap - 48, width, 48], nav, "bar above screen edge")
    peers(".planet-tabs", "home-mode", ["new", "rank", "hot"])
    go(4, "mine")
    peers(".desk-tabs", "desk-mode", ["liked", "saved", "recent", "works"])
    assert all(page.locator(s).count() for s in (".com-profile", ".com-shortcuts", ".profile-shelf"))
    go(3, "forum")
    peers(".forum-tabs", "forum-tab", ["messages", "activity", "community"])

    if (width, height) == SIZES[0]:
        # Pin a real long feed's selector and switch to a short inbox.
        main.evaluate("e=>e.scrollTop=210")
        page.wait_for_function("navBox('.forum-tabs')[1] < 1")
        pinned = box(".forum-tabs")
        tap_visible('[data-act=forum-tab][data-id=messages]')
        stable(pinned, box(".forum-tabs"), "pinned short page")
        tap_visible('[data-act=forum-tab][data-id=community]')
        stable(pinned, box(".forum-tabs"), "pinned long page")
        report["pinned_forum"] = pinned

    go(1, "discover")
    # A rebuilt, horizontally scrollable category strip keeps the tapped chip in sight.
    rail = page.locator(".dir-types")
    rail.evaluate("e=>e.scrollLeft=e.scrollWidth")
    right = rail.evaluate("e=>e.scrollLeft")
    rail.locator("button").last.tap()
    held = rail.evaluate("e=>e.scrollLeft")
    assert abs(held - right) < 1, (right, held)
    rail.locator("button").last.tap()
    peers(".dir-sort", "rank", ["rise", "new", "hot"])

    if (width, height) == SIZES[0]:
        page.mouse.move(width // 2, height - 115)
        page.mouse.wheel(0, 160)
        expect(app).to_have_attribute("data-feed-dock", "hidden")
        page.wait_for_function("document.querySelector('main').clientHeight===innerHeight")
        page.wait_for_timeout(210)
        report["concealed"] = box(".dockarea")
        assert report["concealed"][1] >= height
        page.evaluate("navFrames.length=0")
        first = page.locator(".dir-card").first
        work_id = first.get_attribute("data-id")
        first.tap()
        expect(app).to_have_attribute("data-page", "detail")
        actions = box("#jz-actions")
        stable(initial, box(".dockarea"), "detail")
        assert abs(actions[1] + actions[3] - initial[1]) < 1
        main.locator('[data-act=save-work]').tap()
        page.keyboard.press("Escape")
        expect(app).to_have_attribute("data-page", "discover")
        page.wait_for_timeout(220)
        frames = page.evaluate("navFrames")
        for route in ("detail", "discover"):
            shown = [f for f in frames if f["route"] == route and not f["hidden"]]
            assert shown, route
            for f in shown:
                stable(initial, f["dock"], route + " frame")
        report["detail_actionbar"] = actions
        report["route_frames_checked"] = len(frames)
        go(4, "mine")
        shelf = box(".desk-tabs")
        page.locator('[data-act=desk-mode][data-id=saved]').tap()
        expect(main.locator(f'.profile-items [data-act=open][data-id="{work_id}"]')).to_be_visible()
        stable(shelf, box(".desk-tabs"), "saved collection with a work")
        report["populated_shelf"] = {"work": work_id, "tabs": shelf}
        # A resize while editing models interactive-widget=resizes-content. The
        # keyboard itself requires a phone OS and is outside this desktop run.
        dock.nth(2).tap()
        expect(page.locator("#planet-compose-sheet")).to_be_visible()
        page.locator('[data-compose-route="publish"]').tap()
        expect(app).to_have_attribute("data-page", "publish")
        page.locator('main input:not([type=file])').first.focus()
        page.set_viewport_size({"width": width, "height": 330})
        stable([0, 330 - initial[3], width, initial[3]], box(".dockarea"), "resized viewport")
        page.set_viewport_size({"width": width, "height": height})
        stable(initial, box(".dockarea"), "keyboard close")
        report["keyboard_resized_height"] = 330
    assert not errors, errors
    page.close()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=BASE)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        report = [check(browser, args.url, *size) for size in SIZES]
        browser.close()
    hashes = {result.pop("preview_sha256") for result in report}
    assert len(hashes) == 1, "The served preview changed while checking viewports."
    text = json.dumps({"status": "passed", "url": args.url, "preview_sha256": hashes.pop(), "checks": report},
                      ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
