"""Exercise real touch, mouse-wheel and keyboard input on the three feed routes."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "ui/src"
DEFAULT = ROOT / "灵感星球-首页预览.html"


def verify(preview):
    evidence = {"checked_at": datetime.now(timezone.utc).isoformat(),
                "preview_sha256": hashlib.sha256(preview.read_bytes()).hexdigest(),
                "viewport": [390, 844], "routes": {}, "checks": [], "errors": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                               is_mobile=True, has_touch=True, reduced_motion="no-preference")
        page.set_default_timeout(4500)
        page.on("pageerror", lambda e: evidence["errors"].append(str(e)))
        page.goto(preview.as_uri())
        page.evaluate("document.fonts.ready")
        cdp = page.context.new_cdp_session(page)
        app = page.locator("#jz-pocket-062")
        dock = page.locator(".dockarea")
        main = page.locator("main")
        page.evaluate("""() => {
          const app=document.querySelector('#jz-pocket-062'), m=app.querySelector('main'),d=app.querySelector('.dockarea');
          window.feedStates=[];window.trustedMoves=0;window.scrollPeak=0;
          m.addEventListener('scroll',()=>scrollPeak=Math.max(scrollPeak,m.scrollTop),{passive:true});
          m.addEventListener('touchmove',e=>{if(e.isTrusted)trustedMoves++},{passive:true});
          new MutationObserver(()=>feedStates.push(app.dataset.feedDock||'visible')).observe(app,{attributes:true,attributeFilter:['data-feed-dock']});
          window.metrics=()=>({top:Math.round(m.scrollTop),height:m.clientHeight,content:m.scrollHeight,dockHeight:Math.round(d.offsetHeight + parseFloat(getComputedStyle(d).marginTop)),
           dockTop:Math.round(d.getBoundingClientRect().top),viewport:innerHeight,mainAtBottom:!!document.elementFromPoint(10,innerHeight-3)?.closest('main')});
        }""")
        def sample():
            return page.evaluate("metrics()")

        def touch(kind, x=10, y=538):
            point = [] if kind in ("touchEnd", "touchCancel") else [{"x":x,"y":y,"id":1,"radiusX":3,"radiusY":3}]
            cdp.send("Input.dispatchTouchEvent", {"type":kind, "touchPoints":point})

        def neutral():
            return page.evaluate("""() => {
              for(let y=480;y<690;y+=11) for(const x of [3,8,15,195,380,2])
                if([y,y-4].every(v=>{
                  const e=document.elementFromPoint(x,v);
                  return e?.closest('main') && !e.closest('[data-act],button,a,input,[role=button],header,nav');
                }))return [x,y];
              throw Error('No neutral spot for feed input');
            }""")

        def stroke(dy, x=None, y=None, steps=8, hold=100):
            if x is None: x,y=neutral()
            touch("touchStart",x,y)
            for n in range(1,steps+1):
                touch("touchMove",x,y+dy*n/steps)
                page.wait_for_timeout(20)
            if hold:
                page.wait_for_timeout(hold)
            touch("touchEnd")

        def shown():
            expect(app).not_to_have_attribute("data-feed-dock","hidden")

        def concealed():
            try: expect(app).to_have_attribute("data-feed-dock","hidden",timeout=1600)
            except AssertionError as exc:
                raise AssertionError(f"{app.get_attribute('data-page')}: {sample()}, states={page.evaluate('feedStates')}") from exc
            page.wait_for_function("metrics().mainAtBottom && metrics().height >= metrics().viewport-1")

        def go(slot,name):
            dock.locator(".dockbtn").nth(slot).tap()
            expect(app).to_have_attribute("data-page",name)
            shown()
            page.wait_for_timeout(220)

        for name,slot,sign in [("home",0,-1),("discover",1,1),("forum",3,-1)]:
            go(slot,name)
            before=sample()
            if name == "forum" and before["content"] - before["height"] <= 16:
                # The compact dock leaves this real feed with only 14px of
                # overflow at 390x844. Exercise both sides of the reading guard.
                stroke(-90)
                shown()
                evidence["short_forum"] = {"before": before, "after_swipe": sample()}
                page.set_viewport_size({"width": 390, "height": 760})
                go(slot, name)
                before=sample()
                assert before["content"] - before["height"] > 16, before
            page.evaluate('window.scrollPeak=0')
            if name=='forum':
                post=page.locator('button.post-link').first.bounding_box()
                stroke(-90,x=post['x']+35,y=post['y']+24)
            else: stroke(-90)
            concealed()
            after=sample()
            peak=page.evaluate('window.scrollPeak')
            assert peak>before["top"] and after["height"]-before["height"]==before["dockHeight"],(name,before,after)
            if before["content"]>after["height"]:
                assert after["top"]>before["top"],(name,before,after)
            else:
                assert after["top"]==0 and after["content"]==after["height"],(name,before,after)
            # Fake momentum by continuing the same direction is not enough: native
            # scrolling and a 4px jitter must leave the state unchanged.
            count=page.evaluate("feedStates.length")
            page.wait_for_timeout(340)
            stroke(-4,steps=2,hold=0)
            concealed()
            assert page.evaluate("feedStates.length")==count
            page.wait_for_timeout(320)
            stroke(sign*24,steps=3)
            shown()
            evidence["routes"][name]={"before":before,"concealed":after,"peak_scroll_px":peak,"wake_gesture_px":sign*24}
        page.set_viewport_size({"width":390,"height":844})
        evidence["checks"].append("All three native touch feeds give the content the complete dock area; jitter and time alone do not show it, and small fresh pans in either direction do.")

        go(1,"discover")
        # The categories really receive horizontal touch; no modal or feed transition.
        rail=page.locator(".dir-types").bounding_box()
        x=rail["x"]+rail["width"]*.72; y=rail["y"]+rail["height"]*.5
        count=page.evaluate("feedStates.length")
        touch("touchStart",x,y)
        for dx in (14,34,75,103):
            touch("touchMove",x-dx,y+2)
        touch("touchEnd")
        shown()
        assert page.evaluate("feedStates.length")==count
        evidence["checks"].append("A real horizontal swipe on the existing category strip leaves the dock unchanged.")
        # Reverse without lifting or waiting for the pause window.
        touch("touchStart")
        for y in range(520,419,-12):
            touch("touchMove",10,y)
        concealed()
        touch("touchMove",10,446); touch("touchMove",10,459)
        shown()
        touch("touchEnd")
        evidence["checks"].append("A short reverse pan within the same finger contact reveals the dock.")
        page.wait_for_timeout(320)
        # Flick: allow the browser to run genuine momentum before checking the dock.
        touch("touchStart",10,520)
        for y in (500,474,430,374,300): touch("touchMove",10,y)
        touch("touchEnd")
        concealed()
        count=page.evaluate("feedStates.length")
        page.wait_for_timeout(650)
        assert page.evaluate("feedStates.length")==count
        evidence["checks"].append("A native fast flick, its inertial tail and the lower boundary do not oscillate the dock.")
        # Even at a hard content boundary a fresh small downwards pan can recover it.
        page.wait_for_timeout(100)
        stroke(-28,steps=3)
        shown()
        go(0,"home"); go(1,"discover")
        stroke(-90); concealed()
        card=page.locator(".plaza-grid .dir-card").nth(1)
        card.tap()
        expect(app).to_have_attribute("data-page","detail")
        shown()
        page.keyboard.press("Escape")
        expect(app).to_have_attribute("data-page","discover")
        shown()
        evidence["checks"].append("Opening a real work from the concealed feed and returning restores a visible dock.")
        page.emulate_media(reduced_motion="reduce")
        go(0,"home"); go(1,"discover")
        stroke(-92); concealed()
        duration=dock.evaluate("d=>getComputedStyle(d).transitionDuration")
        assert all(float(v.strip().removesuffix("s"))==0 for v in duration.split(",")),duration
        page.keyboard.press("Tab")
        shown()
        evidence["checks"].append("Reduced motion skips the dock transition entirely. Keyboard navigation immediately reveals it.")
        go(0,"home"); go(1,"discover")
        page.mouse.move(10,518); page.mouse.wheel(0,135); concealed()
        page.wait_for_timeout(350); page.mouse.wheel(0,-25); shown()
        evidence["checks"].append("Trusted desktop wheel input conceals and reveals the same content viewport.")
        # The wide/short-content variant uses a real viewport (no mocked scroll heights).
        page.set_viewport_size({"width":390,"height":1500})
        go(0,"home")
        short=sample()
        assert short["content"]-short["height"]<25,short
        stroke(-112); shown()
        evidence["checks"].append("A feed that fits the taller viewport stays visible after a genuine swipe.")
        evidence["trusted_touch_moves"]=page.evaluate("trustedMoves")
        assert evidence["trusted_touch_moves"]>20
        browser.close()
    assert not evidence["errors"],evidence["errors"]
    evidence["status"]="passed"
    return evidence


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview",type=Path,default=DEFAULT)
    parser.add_argument("--with-local-module",action="store_true",
                        help="Test the new sources inside a temporary copy of a pre-integration preview.")
    parser.add_argument("--report",type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as temp:
        preview=args.preview.resolve()
        if args.with_local_module:
            html=preview.read_text("utf-8")
            css=(SRC/"planet-scrollnav.css").read_text("utf-8")
            js=(SRC/"planet-scrollnav.js").read_text("utf-8")
            html=html.replace("</style>","</style><style>"+css+"</style>",1)
            marker="// Intent comes from the finger or wheel,"
            if marker in html:
                start=html.index(marker)
                end=html.index("\n})();",start)+len("\n})();")
                html=html[:start]+js+html[end:]
            else:
                html=html.replace("</body>","<script>"+js+"</script></body>",1)
            preview=Path(temp)/"scrollnav-preview.html"
            preview.write_text(html,encoding="utf-8")
        report=verify(preview)
    text=json.dumps(report,ensure_ascii=False,indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(text+"\n",encoding="utf-8")
    print(text)


if __name__=="__main__":
    main()
