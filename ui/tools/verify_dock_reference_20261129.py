"""Isolated Chrome checks for the raised reference dock; never submits content."""
import argparse
import hashlib
import io
import json
import math
import traceback
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "ui/previews/dock-reference-20261129"
SIZES = [(320, 685), (390, 844), (473, 685), (1018, 685)]
APP = "#jz-pocket-062"
BEFORE_HTML = ROOT / "ui/checkpoints/dock-reference-20261129/before-html/served.html"
SIDE_SLOTS = [(0, "home"), (1, "discover"), (3, "forum"), (4, "mine")]

INSTRUMENT = """(() => {
  window.__dockQA = {opens:0, submits:0};
  const original = HTMLDialogElement.prototype.showModal;
  HTMLDialogElement.prototype.showModal = function(...args) {
    if(this.id === 'planet-compose-sheet') window.__dockQA.opens++;
    return original.apply(this,args);
  };
  document.addEventListener('submit',event => {
    window.__dockQA.submits++;
    event.preventDefault(); event.stopImmediatePropagation();
  },true);
})()"""

MEASURE = """() => {
  const app=document.querySelector('#jz-pocket-062');
  const box=e=>{const r=e.getBoundingClientRect();
    return {x:r.x,y:r.y,width:r.width,height:r.height,bottom:r.bottom,right:r.right};};
  const area=app.querySelector('.dockarea'),nav=area.querySelector('.dock');
  const track=nav.querySelector('.track'),circle=track.querySelector('.dock-publish i');
  const areaStyle=getComputedStyle(area),pseudo=getComputedStyle(nav,'::before');
  const circleStyle=getComputedStyle(circle);
  return {shell:box(app),area:box(area),nav:box(nav),track:box(track),circle:box(circle),
    areaStyle:{paddingTop:areaStyle.paddingTop,paddingBottom:areaStyle.paddingBottom},
    pseudo:{content:pseudo.content,pointerEvents:pseudo.pointerEvents,background:pseudo.backgroundImage},
    circleStyle:{clipPath:circleStyle.clipPath,borderRadius:circleStyle.borderRadius,
      pointerEvents:circleStyle.pointerEvents},
    buttons:[...track.querySelectorAll('.dockbtn')].map(e=>({...box(e),
      action:e.dataset.act,route:e.dataset.route||null,label:e.getAttribute('aria-label')})),
    overflow:{document:document.documentElement.scrollWidth>innerWidth+1,
      shell:app.scrollWidth>app.clientWidth+1},viewport:[innerWidth,innerHeight]};
}"""


def near(actual, expected, label, tolerance=1):
    assert abs(actual - expected) <= tolerance, f"{label}: {actual} != {expected}"


def ready(page):
    page.wait_for_function("""() => !!document.querySelector('.planet-app .dock-publish') &&
      !document.querySelector('.planet-loader,.app[inert]')""")
    page.evaluate("document.fonts.ready")


def settle_capture(page):
    page.evaluate("document.fonts.ready")
    page.evaluate("""() => new Promise(resolve =>
      requestAnimationFrame(() => requestAnimationFrame(resolve)))""")


def native_crop(image, rect):
    """Crop viewport raster pixels; never ask Chrome to re-raster a clip."""
    bounds = (max(0, math.floor(rect["x"])), max(0, math.floor(rect["y"])),
              min(image.width, math.ceil(rect["x"] + rect["width"])),
              min(image.height, math.ceil(rect["y"] + rect["height"])))
    return image.crop(bounds), bounds


def screenshots(page, out, stem):
    settle_capture(page)
    full_bytes = page.screenshot(path=str(out / f"{stem}.png"), animations="disabled")
    image = Image.open(io.BytesIO(full_bytes)).convert("RGB")
    area = page.locator(".dockarea").bounding_box()
    assert area, "Dock area is not visible for capture"
    viewport = page.viewport_size
    top = max(0, area["y"] - 16)
    bottom = min(viewport["height"], area["y"] + area["height"])
    dock_image, _ = native_crop(image, {
        "x": max(0, area["x"]), "y": top,
        "width": min(area["width"], viewport["width"] - max(0, area["x"])),
        "height": bottom - top,
    })
    dock_image.save(out / f"{stem}-dock.png")
    return image


def geometry(result):
    near(result["shell"]["width"], min(result["viewport"][0], 480), "App shell width")
    near(float(result["areaStyle"]["paddingTop"].removesuffix("px")), 17, "Original rise layout space")
    near(result["nav"]["height"], 48, "Original navigation height")
    near(float(result["areaStyle"]["paddingBottom"].removesuffix("px")),
         26 if result["shell"]["width"] < 360 else 32, "Original bottom clearance")
    circle = result["circle"]
    near(circle["width"], 56, "Publish circle width")
    near(circle["height"], 56, "Publish circle height")
    assert result["circleStyle"]["clipPath"] == "none", result["circleStyle"]
    assert result["circleStyle"]["borderRadius"] in ("50%", "28px"), result["circleStyle"]
    assert result["circleStyle"]["pointerEvents"] != "none", result["circleStyle"]
    assert result["pseudo"]["content"] not in ("none", "normal"), result["pseudo"]
    assert result["pseudo"]["pointerEvents"] == "none", result["pseudo"]
    assert circle["y"] >= result["area"]["y"] - 1, "Circle escapes measured dock area"
    assert circle["bottom"] <= result["area"]["bottom"] + 1, "Circle escapes bottom area"
    near(circle["x"] + circle["width"] / 2,
         result["track"]["x"] + result["track"]["width"] / 2, "Publish center")
    buttons = result["buttons"]
    assert len(buttons) == 5, buttons
    assert [b["route"] for b in buttons] == ["home", "discover", None, "forum", "mine"], buttons
    unit = result["track"]["width"] / 5
    for index, button in enumerate(buttons):
        near(button["width"], unit, f"Slot {index} width")
        near(button["x"] + button["width"] / 2,
             result["track"]["x"] + unit * (index + .5), f"Slot {index} center")
        assert button["width"] >= 44 and button["height"] >= 44, button
        assert button["label"], button
    assert not any(result["overflow"].values()), result["overflow"]


SIDE_MEASURE = """() => {
  const props=['display','position','paddingTop','paddingRight','paddingBottom','paddingLeft','gap',
    'rowGap','columnGap','justifyContent','alignItems','flexDirection','fontFamily','fontSize',
    'fontWeight','lineHeight','letterSpacing','color','backgroundColor','borderRadius','opacity',
    'fill','fillOpacity','stroke','strokeWidth','transform'];
  const describe=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);
    return {box:{x:r.x,y:r.y,width:r.width,height:r.height},
      style:Object.fromEntries(props.map(p=>[p,s[p]]))};};
  return [...document.querySelectorAll('.dockbtn[data-act=tab]')].map(e=>({
    route:e.dataset.route,label:e.querySelector('span').textContent,
    selected:e.getAttribute('aria-current'),button:describe(e),icon:describe(e.querySelector('svg')),
    svgOuterHTML:e.querySelector('svg').outerHTML,
    text:describe(e.querySelector('span')),
    glyph:[...e.querySelectorAll('svg *')].map(node=>({tag:node.tagName,
      attributes:Object.fromEntries([...node.attributes].map(a=>[a.name,a.value])),...describe(node)}))
  }));
}"""


def assert_same_side(before, after, trail="side"):
    if isinstance(before, dict):
        assert before.keys() == after.keys(), f"{trail}: keys changed"
        for key in before:
            assert_same_side(before[key], after[key], f"{trail}.{key}")
    elif isinstance(before, list):
        assert len(before) == len(after), f"{trail}: count changed"
        for index, (prior, current) in enumerate(zip(before, after)):
            assert_same_side(prior, current, f"{trail}[{index}]")
    elif isinstance(before, (int, float)):
        near(after, before, trail, .15)
    else:
        assert before == after, f"{trail}: {before!r} -> {after!r}"


def unchanged_sides(browser, page, out, stem, width, height, record):
    """Load the actual pre-change HTML, including its original JS and CSS."""
    baseline_url = BEFORE_HTML.resolve().as_uri()
    record.update(baseline_url=baseline_url,
                  baseline_sha256=hashlib.sha256(BEFORE_HTML.read_bytes()).hexdigest(),
                  baseline_source="Actual served HTML saved before this dock revision; no CSS/JS injection",
                  pixel_capture="Native integer crop of full viewport PNG, without scaling or Chrome clip re-rasterization",
                  states=[], page_errors=[])
    baseline = browser.new_context(viewport={"width": width, "height": height},
                                   device_scale_factor=1, has_touch=True,
                                   is_mobile=width < 680, reduced_motion="reduce")
    baseline.route("**/*", lambda route: route.continue_() if route.request.method in ("GET", "HEAD") else route.abort())
    baseline.add_init_script(INSTRUMENT)
    prior = baseline.new_page()
    prior.set_default_timeout(6500)
    prior.on("pageerror", lambda error: record["page_errors"].append(str(error)))
    page.emulate_media(reduced_motion="reduce")
    try:
        response = prior.goto(baseline_url)
        if response:
            assert response.ok, f"Baseline HTML response status {response.status}"
            assert hashlib.sha256(response.body()).hexdigest() == record["baseline_sha256"], "Baseline HTML bytes changed"
        ready(prior)
        for slot, route in SIDE_SLOTS:
            for target in (prior, page):
                target.locator(".track .dockbtn").nth(slot).click()
                expect(target.locator(APP)).to_have_attribute("data-page", route)
                target.mouse.move(1, 1)
                # Remove transient pointer/keyboard focus from screenshots, not state.
                target.evaluate("document.activeElement?.blur()")
                target.wait_for_timeout(60)
            before = prior.evaluate(SIDE_MEASURE)
            after = page.evaluate(SIDE_MEASURE)
            pixels = []
            state = {"selected_route": route, "baseline": before, "current": after,
                     "side_pixel_comparison": pixels}
            record["states"].append(state)
            prior_image = screenshots(prior, out, f"{stem}-baseline-{route}")
            current_image = screenshots(page, out, f"{stem}-current-{route}")
            assert_same_side(before, after, route)
            for index, (side_slot, side_route) in enumerate(SIDE_SLOTS):
                for part in ("icon", "text"):
                    # The central shoulder may slightly enter an adjacent slot's
                    # empty background. Compare actual icon/label pixels only.
                    rect = before[index][part]["box"]
                    a, bounds = native_crop(prior_image, rect)
                    b, current_bounds = native_crop(current_image, after[index][part]["box"])
                    assert bounds == current_bounds, f"{route}/{side_route}/{part}: native crop bounds changed"
                    names = [f"{stem}-{route}-{side_route}-{part}-{version}.png" for version in ("baseline", "current")]
                    for name, image in zip(names, (a, b)):
                        image.save(out / name)
                    assert a.size == b.size, f"{route}/{side_route}/{part}: screenshot size changed"
                    difference = ImageChops.difference(a, b)
                    samples = difference.get_flattened_data() if hasattr(difference, "get_flattened_data") else difference.getdata()
                    changed = sum(1 for color in samples if max(color) > 2)
                    comparison = {"route": side_route, "part": part,
                                  "changed_pixels_above_2": changed, "difference_bbox": difference.getbbox(),
                                  "native_crop_bounds": bounds, "files": names,
                                  "full_viewport_sources": [f"{stem}-baseline-{route}.png", f"{stem}-current-{route}.png"]}
                    pixels.append(comparison)
                    assert changed == 0, f"{route}/{side_route}/{part}: {changed} content pixels changed"
            state["status"] = "passed"
        assert not record["page_errors"], record["page_errors"]
    finally:
        page.emulate_media(reduced_motion="no-preference")
        baseline.close()


def interactions(page, out, stem):
    app = page.locator(APP)
    buttons = page.locator(".track .dockbtn")
    publish = page.locator(".dock-publish")
    dialog = page.locator("#planet-compose-sheet")
    checks = []

    def go(slot, route):
        buttons.nth(slot).click()
        expect(app).to_have_attribute("data-page", route)
        expect(buttons.nth(slot)).to_have_attribute("aria-current", "page")

    def opened_once(before):
        expect(dialog).to_be_visible()
        expect(publish).to_have_attribute("aria-expanded", "true")
        page.wait_for_timeout(260)
        assert page.evaluate("__dockQA.opens") == before + 1, "Publish opened more than once"
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        expect(publish).to_have_attribute("aria-expanded", "false")
        expect(publish).to_be_focused()

    for method in ("mouse", "touch"):
        circle = publish.locator("i").bounding_box()
        x, y = circle["x"] + circle["width"] / 2, circle["y"] + 4
        assert page.evaluate("""([x,y]) => document.elementFromPoint(x,y)?.closest('.dockbtn')?.dataset.act
          === 'compose-menu'""", [x, y]), f"Upper circle point is not clickable ({method})"
        before = page.evaluate("__dockQA.opens")
        if method == "mouse":
            page.mouse.click(x, y)
        else:
            page.touchscreen.tap(x, y)
        opened_once(before)
        checks.append(f"{method}: upper circle click opens once; Escape returns focus")

    for slot, route in [(0, "home"), (1, "discover"), (3, "forum"), (4, "mine")]:
        go(slot, route)
    checks.append("All four tabs navigate and expose their selected state")

    buttons.nth(0).focus()
    page.keyboard.press("Home")
    expect(app).to_have_attribute("data-page", "home")
    page.keyboard.press("ArrowRight")
    expect(buttons.nth(1)).to_be_focused()
    expect(app).to_have_attribute("data-page", "discover")
    page.keyboard.press("ArrowRight")
    expect(publish).to_be_focused()
    expect(app).to_have_attribute("data-page", "discover")
    before = page.evaluate("__dockQA.opens")
    page.keyboard.press("Enter")
    opened_once(before)
    page.keyboard.press("ArrowRight")
    expect(buttons.nth(3)).to_be_focused()
    expect(app).to_have_attribute("data-page", "forum")
    page.keyboard.press("End")
    expect(buttons.nth(4)).to_be_focused()
    expect(app).to_have_attribute("data-page", "mine")
    page.keyboard.press("Home")
    page.keyboard.press("ArrowLeft")
    expect(buttons.nth(4)).to_be_focused()
    expect(app).to_have_attribute("data-page", "mine")
    checks.append("Keyboard arrows cross Publish without navigation; Enter, Home, End and wrapping work")

    go(0, "home")
    before = page.evaluate("__dockQA.opens")
    for end_slot, expected_route in [(4, "mine"), (2, "home")]:
        go(0, "home")
        start, end = buttons.nth(0).bounding_box(), buttons.nth(end_slot).bounding_box()
        y = start["y"] + start["height"] / 2
        page.mouse.move(start["x"] + start["width"] / 2, y)
        page.mouse.down()
        page.mouse.move(end["x"] + end["width"] / 2, y, steps=14)
        page.mouse.up()
        expect(app).to_have_attribute("data-page", expected_route)
        expect(dialog).to_be_hidden()
        assert page.evaluate("__dockQA.opens") == before, "Dragging through Publish opened it"
    checks.append("Dragging across the center selects a tab; releasing on center never publishes")

    go(0, "home")
    publish.click()
    expect(dialog).to_be_visible()
    page.locator('[data-compose-route="publish"]').click()
    expect(app).to_have_attribute("data-page", "publish")
    expect(page.locator(".dockarea")).to_be_hidden()
    assert page.locator(".dockarea").evaluate("el=>el.inert"), "Task dock is not inert"
    page.locator('main [data-act="back"]').first.click()
    expect(app).to_have_attribute("data-page", "home")
    expect(page.locator(".dockarea")).to_be_visible()
    checks.append("Opening an empty publish editor hides/inerts the dock; Back restores it; no submit")

    go(1, "discover")
    main = page.locator("main")
    before_height = main.evaluate("el=>el.clientHeight")
    dock_height = page.locator(".dockarea").evaluate("el=>el.offsetHeight")
    assert main.evaluate("el=>el.scrollHeight-el.clientHeight>16"), "No long feed for scroll test"
    main.evaluate("el=>el.scrollTop=Math.min(30,el.scrollHeight-el.clientHeight)")
    point = main.evaluate("""main => {
      const r=main.getBoundingClientRect();
      for(const x of [r.left+5,r.left+r.width/2,r.right-5])
        for(let y=r.top+r.height*.45;y<r.bottom-12;y+=19){
          const e=document.elementFromPoint(x,y);
          if(e && main.contains(e) && !e.closest('.planet-tabs,.dir-types,.dir-sort-row,.forum-tabs,dialog,input,textarea,select,[role=tablist]'))
            return [x,y];
        }
      throw Error('No safe feed wheel target');
    }""")
    page.mouse.move(*point)
    page.mouse.wheel(0, 180)
    expect(app).to_have_attribute("data-feed-dock", "hidden")
    page.wait_for_timeout(260)
    area = page.locator(".dockarea").bounding_box()
    assert area["y"] >= page.viewport_size["height"] - 1, area
    near(main.evaluate("el=>el.clientHeight") - before_height, dock_height, "Hidden dock reclaimed space", 2)
    page.screenshot(path=str(out / f"{stem}-dock-hidden.png"), animations="disabled")
    page.wait_for_timeout(280)
    page.mouse.wheel(0, -50)
    expect(app).not_to_have_attribute("data-feed-dock", "hidden")
    expect(page.locator(".dockarea")).to_be_visible()
    checks.append("Intentional feed scroll hides entire contour and returns its layout space; reverse wheel restores it")
    assert page.evaluate("__dockQA.submits") == 0, "Unexpected form submit attempted"
    return checks


def run_case(browser, url, out, width, height, capture_only):
    context = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=1, has_touch=True,
                                  is_mobile=width < 680, reduced_motion="no-preference")
    context.route("**/*", lambda route: route.continue_() if route.request.method in ("GET", "HEAD") else route.abort())
    context.add_init_script(INSTRUMENT)
    page = context.new_page()
    page.set_default_timeout(6500)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    result = {"viewport": [width, height], "checks": [], "page_errors": errors}
    stem = f"{width}x{height}"
    try:
        response = page.goto(url)
        if response:
            assert response.ok, f"Preview response status {response.status}"
            result["preview_sha256"] = hashlib.sha256(response.body()).hexdigest()
        ready(page)
        result["geometry"] = page.evaluate(MEASURE)
        screenshots(page, out, stem)
        if not capture_only:
            geometry(result["geometry"])
            result["checks"].append("Five equal slots, visible labels, 44px targets, 56px unclipped circle, original 17px rise/48px bar/32-or-26px gap and no overflow")
            result["side_preservation"] = {}
            unchanged_sides(browser, page, out, stem, width, height, result["side_preservation"])
            result["checks"].append("Four side buttons match actual pre-change served HTML: original SVG markup/paths, geometry, typography, colors and icon/label pixels in every selected state")
            page.locator('.dockbtn[data-route="home"]').click()
            result["checks"].extend(interactions(page, out, stem))
        assert not errors, errors
        result["status"] = "captured" if capture_only else "passed"
    except Exception as error:
        result.update(status="failed", error=str(error), traceback=traceback.format_exc())
        try:
            page.screenshot(path=str(out / f"{stem}-failure.png"), animations="disabled")
        except Exception:
            pass
    finally:
        context.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8792/app")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--capture-only", action="store_true", help="Capture the original UI without requiring new dock geometry")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "url": args.url,
              "capture_only": args.capture_only, "isolation": "Fresh Chrome contexts; no user browser, no form submissions", "runs": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True, args=["--no-proxy-server"])
        try:
            for width, height in SIZES:
                result = run_case(browser, args.url, args.out, width, height, args.capture_only)
                report["runs"].append(result)
                print(f"{width}x{height}: {result['status']} {result.get('error','')}", flush=True)
        finally:
            browser.close()
    hashes = {run.get("preview_sha256") for run in report["runs"] if run.get("preview_sha256")}
    report["consistent_preview"] = len(hashes) == 1
    report["status"] = "failed" if any(run["status"] == "failed" for run in report["runs"]) or len(hashes) > 1 else "captured" if args.capture_only else "passed"
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Report: {args.out / 'report.json'}", flush=True)
    raise SystemExit(1 if report["status"] == "failed" else 0)


if __name__ == "__main__":
    main()
