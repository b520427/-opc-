"""Verify the five-slot navigation on the built standalone preview in Chrome."""
import json
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
PREVIEW = ROOT / "灵感星球-首页预览.html"
OUT = ROOT / "ui/previews/planet-release/navigation.json"


def run(report):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        page = browser.new_page(viewport={"width":390,"height":844}, device_scale_factor=1,
                                is_mobile=True, has_touch=True, reduced_motion="no-preference")
        page.set_default_timeout(5500)
        page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
        page.goto(PREVIEW.as_uri())
        app = page.locator("#jz-pocket-062")
        buttons = page.locator(".track .dockbtn")
        marker = page.locator(".track .marker")
        track = page.locator(".track")
        check = report["checks"].append
        expect(buttons).to_have_count(5)
        expect(marker).to_be_visible()
        expect(marker.locator(".gel")).to_be_visible()
        page.evaluate("""() => {
          window.navPosition=()=>{
            const m=document.querySelector('.track .marker'),rect=m.getBoundingClientRect();
            return (rect.x-m.parentElement.getBoundingClientRect().x)/rect.width;
          };
          window.navTouches={};
          window.navInput=[];
          for(const type of ['pointerdown','pointerup','touchend','click']){
            document.addEventListener(type,e=>navInput.push({type,target:e.target.closest('button')?.dataset.act||e.target.tagName,
              ms:Math.round(e.timeStamp),id:e.pointerId}),true);
          }
          for(const type of ['pointerdown','pointermove','pointerup','pointercancel']){
            document.addEventListener(type,e=>{
              if(e.isTrusted && e.pointerType==='touch')navTouches[type]=(navTouches[type]||0)+1;
            },true);
          }
        }""")
        width = track.bounding_box()["width"]
        assert abs(marker.bounding_box()["width"] * 5 - width) < 1

        def route(name):
            expect(app).to_have_attribute("data-page", name)

        def settled(slot):
            page.wait_for_function("i=>Math.abs(navPosition()-i)<0.0002",arg=slot)
            expect(buttons.nth(slot)).to_have_attribute("data-under-lens", "")

        def current(slot, name):
            settled(slot)
            route(name)
            expect(buttons.nth(slot)).to_have_attribute("aria-current", "page")
            expect(track.locator('[aria-current="page"]')).to_have_count(1)

        cdp = page.context.new_cdp_session(page)
        def touch(kind, slot=None):
            box = track.bounding_box()
            points = [] if slot is None else [
                {"x":box["x"] + (slot + .5)*box["width"]/5,
                 "y":box["y"] + box["height"]*.5, "radiusX":3, "radiusY":3, "id":1}
            ]
            cdp.send("Input.dispatchTouchEvent",{"type":kind, "touchPoints":points})

        def move(slot):
            touch("touchMove",slot)
            page.wait_for_function("i=>Math.abs(navPosition()-i)<.045",arg=slot)
            return round(page.evaluate("navPosition()"), 3)

        current(0,"home")
        touch("touchStart",0)
        samples = [move(x) for x in [.67,1.31,2.08,3.05,3.78]]
        route("home")
        expect(buttons.nth(0)).to_have_attribute("aria-current","page")
        touch("touchEnd")
        current(4,"mine")
        expect(page.locator('#planet-compose-sheet')).not_to_be_visible()
        report["touch_positions"] = samples
        check("Trusted touch crossed all five slots. The moving marker followed fractional positions; navigation changed only on release.")

        touch("touchStart",4)
        move(2.04)
        touch("touchEnd")
        current(4,"mine")
        # Use a single input stream for both the drag and the following tap.
        touch("touchStart",2)
        page.wait_for_timeout(85)  # Contact duration of this measured tap.
        touch("touchEnd")
        report["center_input"] = page.evaluate("navInput")
        expect(page.locator('#planet-compose-sheet')).to_be_visible()
        page.locator('[data-compose-route="publish"]').tap()
        route("publish")
        page.locator('main button[data-act="back"]').first.tap()
        current(4,"mine")
        check("Dragging across the center does not open the chooser. A tap opens it, choosing a work opens the editor, and Back restores the tab.")

        touch("touchStart",4)
        move(1.12)
        touch("touchCancel")
        current(4,"mine")
        expect(track).not_to_have_attribute("data-dragging","true")
        check("Trusted touch cancellation returns the marker to the selected tab without changing the route.")
        report["trusted_touch_events"] = page.evaluate("navTouches")
        assert all(report["trusted_touch_events"].get(e,0)>0 for e in
                   ["pointerdown","pointermove","pointerup","pointercancel"])

        # Capture before the app handles the key; read again as the same
        # input event bubbles from the app to the document.
        buttons.nth(4).focus()
        page.keyboard.press("Home")
        page.wait_for_function("navPosition()<3.5 && navPosition()>.2")
        page.evaluate("""() => {
          document.addEventListener('keydown',()=>window.navBefore=navPosition(),{capture:true,once:true});
          document.addEventListener('keydown',()=>window.navInterrupt=[navBefore,navPosition()],{once:true});
        }""")
        page.keyboard.press("ArrowRight")
        current(1,"discover")
        before, after = page.evaluate("navInterrupt")
        assert .02 < before < 3.95 and abs(before-after) < .008, (before,after)
        report["interrupted_slot"] = {"before":before, "after":after}
        check("A second keyboard selection interrupts the moving spring at its current pixel position and lands on the new tab.")

        page.keyboard.press("ArrowRight")
        expect(buttons.nth(2)).to_be_focused()
        route("discover")
        page.keyboard.press("ArrowRight")
        current(3,"forum")
        page.keyboard.press("End")
        current(4,"mine")
        page.keyboard.press("ArrowRight")
        current(0,"home")
        page.keyboard.press("ArrowLeft")
        current(4,"mine")
        page.keyboard.press("Home")
        current(0,"home")
        expect(buttons.nth(0)).to_be_focused()
        check("Arrow keys visit all five focus positions, wrap at either edge, and Home/End select the first/last tab.")

        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function("matchMedia('(prefers-reduced-motion: reduce)').matches")
        page.evaluate("""() => {
          document.addEventListener('keydown',()=>{
            window.navReduced={
              slot:navPosition(),shape:getComputedStyle(document.querySelector('.gel')).transform
            };
          },{once:true});
        }""")
        page.keyboard.press("End")
        reduced = page.evaluate("navReduced")
        assert abs(reduced["slot"]-4)<.001 and reduced["shape"] in ("none","matrix(1, 0, 0, 1, 0, 0)"), reduced
        current(4,"mine")
        check("Reduced motion lands in the chosen slot immediately with an unstretched marker.")

        buttons.nth(1).tap()
        current(1,"discover")
        target = page.locator(".plaza-grid .dir-card").last
        target.scroll_into_view_if_needed()
        target.focus()
        origin = target.get_attribute("data-id")
        main = page.locator("main")
        pos = main.evaluate("el=>el.scrollTop")
        assert pos > 40, pos
        page.keyboard.press("Enter")
        route("detail")
        expect(main.locator("h1").first).to_be_focused()
        page.keyboard.press("Escape")
        route("discover")
        expect(target).to_be_focused()
        recovered = main.evaluate("el=>el.scrollTop")
        assert abs(recovered-pos) < 2, (recovered,pos)
        report["restored_card"]={"work":origin,"before_scroll":pos,"after_scroll":recovered}
        check("Keyboard entry focuses the detail heading. Escape restores the exact directory card and its previous scroll position.")

        buttons.nth(1).tap()
        current(1,"discover")
        trigger = page.locator("main button[data-act=filters]").first
        trigger.focus()
        page.keyboard.press("Enter")
        panel = page.locator("#jz-filters")
        expect(panel).to_be_visible()
        expect(panel.locator("h2")).to_be_focused()
        page.keyboard.press("Shift+Tab")
        expect(panel.locator("#jz-apply")).to_be_focused()
        page.keyboard.press("Tab")
        expect(panel.locator("button[data-act=cancel-filters]")).to_be_focused()
        head = panel.locator('[data-choice="type"] .choice-head')
        head.focus()
        page.keyboard.press("Enter")
        opts = panel.get_by_role("radiogroup", name="作品类型")
        initial = opts.get_by_role("radio", checked=True)
        orig = initial.get_attribute("data-value")
        initial.focus()
        page.keyboard.press("ArrowDown")
        assert opts.get_by_role("radio", checked=True).get_attribute("data-value") != orig
        page.keyboard.press("Escape")
        expect(panel).to_be_hidden()
        expect(trigger).to_be_focused()
        route("discover")
        page.keyboard.press("Enter")
        head.focus()
        page.keyboard.press("Enter")
        assert opts.get_by_role("radio",checked=True).get_attribute("data-value")==orig
        page.keyboard.press("Escape")
        expect(trigger).to_be_focused()
        check("The filter dialog traps Tab/Shift+Tab, supports radio arrows, and Escape discards changes and returns focus to its opener.")
        browser.close()
    assert not report["page_errors"], report["page_errors"]


if __name__=="__main__":
    report={"status":"failed","checked_at":datetime.now(timezone.utc).isoformat(),"checks":[],"page_errors":[]}
    try:
        run(report)
        report["status"]="passed"
    except Exception as error:
        report["error"]=str(error)
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(report,ensure_ascii=False,indent=2))
