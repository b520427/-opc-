"""Exercise the built preview with real font loads, image decode and canvas encoding.

Test gates can hold a native operation's result to reproduce slow devices and
superseded files. No gate or test override is included in the shipped preview.
"""
import argparse
import json
import re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
PREVIEW = ROOT / "灵感星球-首页预览.html"
PROBE = r"""(() => {
  const held = new Set(HOLD_KINDS), operations = {};
  const damageStartup = DAMAGE_STARTUP;
  const paints = [];
  function gate(kind, native) {
    const calls = operations[kind] ??= [];
    if (!held.has(kind)) { calls.push(null); return native; }
    const wait = new Promise(resolve => calls.push(resolve));
    return Promise.all([native, wait]).then(([value]) => value);
  }
  const decode = HTMLImageElement.prototype.decode;
  HTMLImageElement.prototype.decode = function() {
    if (damageStartup && this.closest('.planet-hero-art')) this.src='data:image/png;base64,YmFk';
    const native = decode.call(this);
    if (this.src.startsWith('blob:')) return gate('upload', native);
    if (this.fetchPriority === 'high') return gate('critical', native);
    return native;
  };
  const load = document.fonts.load.bind(document.fonts);
  document.fonts.load = (...args) => gate('font', damageStartup ? load('invalid-font-descriptor') : load(...args));
  new MutationObserver(records => {
    for (const record of records) for (const node of record.addedNodes) {
      if (node.nodeType === 1 && node.matches('.planet-loader')) paints.push(node.className);
    }
  }).observe(document, {childList:true, subtree:true});
  window.loaderProbe = {
    paints, operations,
    hold: key => held.add(key),
    release: (key, index) => operations[key][index](),
    releaseAll: key => { for (const release of operations[key] || []) release?.(); },
    visibility: hidden => {
      Object.defineProperty(document,'hidden',{configurable:true,value:hidden});
      document.dispatchEvent(new Event('visibilitychange'));
    }
  };
})();"""


def png(colour):
    stream = BytesIO()
    Image.new("RGB", (12, 8), colour).save(stream, format="PNG")
    return {"name": colour + ".png", "mimeType": "image/png", "buffer": stream.getvalue()}


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    results = []
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--no-proxy-server"])

        def visit(holds=(), motion="no-preference", freeze=False, damage=False):
            page = browser.new_page(viewport={"width": 390, "height": 844},
                                    reduced_motion=motion, device_scale_factor=1)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_default_timeout(6000)
            if freeze:
                page.clock.install(time=datetime(2030, 1, 1, tzinfo=timezone.utc))
                page.clock.pause_at(datetime(2030, 1, 1, 0, 0, 1, tzinfo=timezone.utc))
            page.add_init_script(PROBE.replace("HOLD_KINDS", json.dumps(list(holds)))
                                 .replace("DAMAGE_STARTUP", json.dumps(damage)))
            page.goto(PREVIEW.as_uri())
            return page

        def act(page, action):
            page.locator(f'button[data-act="{action}"]:visible').first.click()

        # Native image and font work proceeds while the presentation clock is paused.
        fast = visit(freeze=True)
        expect(fast.locator('.app')).not_to_have_attribute('aria-busy', 'true')
        assert fast.evaluate("loaderProbe.operations.critical.length") == 2
        assert fast.evaluate("loaderProbe.operations.font.length") == 1
        fast.clock.run_for(350)
        assert fast.evaluate("loaderProbe.paints") == []
        results.append("Fast boot finishes without painting an indicator.")
        fast.close()

        slow = visit(["critical", "font"])
        screen = slow.locator('.pl-screen')
        expect(screen).to_be_visible()
        expect(slow.locator('.app')).to_have_attribute("inert", "")
        slow.evaluate("loaderProbe.releaseAll('critical')")
        expect(screen).to_be_visible()
        sprite = screen.locator('.pl-mascot')
        poses = sprite.evaluate("""el => {
          const animation = el.getAnimations()[0]; animation.pause();
          return [0,500,700,900,1020,1190,1370,1550].map(time => {
            animation.currentTime=time; return getComputedStyle(el).backgroundPositionX;
          });
        }""")
        assert len(set(poses)) == 8, poses
        sprite.evaluate("el => el.getAnimations()[0].currentTime=1050")
        screen.screenshot(path=str(out / "loading-390x844.png"))
        slow.evaluate("loaderProbe.visibility(true)")
        expect(screen).to_be_hidden()
        slow.evaluate("loaderProbe.visibility(false)")
        expect(screen).to_be_visible()
        slow.emulate_media(reduced_motion="reduce")
        assert sprite.evaluate("el => getComputedStyle(el).animationName") == "none"
        reduced_pose = sprite.evaluate("el => getComputedStyle(el).backgroundPositionX")
        assert reduced_pose == poses[4], (reduced_pose, poses)
        slow.evaluate("loaderProbe.releaseAll('font')")
        expect(screen).to_have_count(0)
        expect(slow.locator('.app')).not_to_have_attribute('inert', '')
        results.append("Slow boot waits for native image and font readiness; eight frames, hidden-tab event, runtime reduced motion, and cleanup verified.")
        slow.close()

        images = visit(["critical"])
        expect(images.locator(".pl-screen")).to_be_visible()
        images.evaluate("loaderProbe.release('critical', 0)")
        expect(images.locator(".pl-screen")).to_be_visible()
        images.evaluate("loaderProbe.release('critical', 1)")
        expect(images.locator(".pl-screen")).to_have_count(0)
        results.append("Boot retains the indicator until the last critical image resolves.")
        images.close()

        bad = visit(["critical"], damage=True)
        expect(bad.locator(".pl-screen")).to_be_visible()
        bad.evaluate("loaderProbe.releaseAll('critical')")
        expect(bad.locator(".pl-screen")).to_have_count(0)
        assert bad.locator(".planet-hero-art img").evaluate("img => img.complete && !img.naturalWidth")
        from compose_path import choose_work
        choose_work(bad)
        expect(bad.locator('form.work-form')).to_be_visible()
        results.append("Native hero decode rejection and a rejected font load release the app; navigation still works.")
        bad.close()

        background = visit(["font"], freeze=True)
        background.evaluate("loaderProbe.visibility(true)")
        background.clock.run_for(350)
        assert background.evaluate("loaderProbe.paints") == []
        background.evaluate("loaderProbe.releaseAll('font')")
        expect(background.locator('.app')).not_to_have_attribute('aria-busy', 'true')
        background.evaluate("loaderProbe.visibility(false)")
        background.clock.run_for(350)
        assert background.evaluate("loaderProbe.paints") == []
        results.append("Work completed while hidden never flashes an obsolete indicator on return.")
        background.close()

        page = visit()
        form = page.locator('form.work-form')
        choose_work(page)
        cover = form.locator('input[name="upload"]')
        submit = form.locator('[type="submit"]')
        count = page.evaluate("loaderProbe.paints.length")
        cover.set_input_files(png("red"))
        expect(submit).to_be_enabled()
        expect(form.locator("#jz-cover-preview")).to_have_attribute("src", re.compile("^data:image/jpeg;"))
        assert page.evaluate("loaderProbe.paints.length") == count
        results.append("A fast valid cover is encoded to JPEG without showing the loader.")

        page.evaluate("loaderProbe.hold('upload')")
        cover.set_input_files(png("green"))
        expect(page.locator(".pl-inline")).to_be_visible()
        expect(submit).to_be_disabled()
        cover.set_input_files(png("blue"))
        expect(page.locator(".pl-inline")).to_be_visible()
        page.evaluate("loaderProbe.release('upload', 1)")
        expect(submit).to_be_disabled()
        expect(page.locator(".pl-inline")).to_be_visible()
        page.evaluate("loaderProbe.release('upload', 2)")
        expect(submit).to_be_enabled()
        expect(page.locator(".pl-inline")).to_have_count(0)
        pixel = form.locator("#jz-cover-preview").evaluate("""async img=>{
          await img.decode(); const c=document.createElement('canvas'); c.width=1;c.height=1;
          const g=c.getContext('2d');g.drawImage(img,0,0,1,1);
          return [...g.getImageData(0,0,1,1).data];
        }""")
        assert pixel[2] > 240 and max(pixel[:2]) < 10, pixel
        results.append("Overlapping cover picks retain the new job and the new blue image's decoded pixel.")

        cover.set_input_files({"name":"broken.png","mimeType":"image/png","buffer":b"broken"})
        expect(form.locator(".formerror")).to_contain_text("无法读取")
        expect(submit).to_be_enabled()
        expect(page.locator(".pl-inline")).to_have_count(0)
        cover.set_input_files(png("red"))
        expect(page.locator(".pl-inline")).to_be_visible()
        act(page, "default-cover")
        expect(page.locator(".pl-inline")).to_have_count(0)
        expected = form.locator("#jz-cover-preview").get_attribute("src")
        page.evaluate("loaderProbe.releaseAll('upload')")
        assert form.locator("#jz-cover-preview").get_attribute("src") == expected
        results.append("A corrupt image restores the submit button and reports the error; resetting the cover cancels pending work.")

        cover.set_input_files(png("green"))
        expect(page.locator(".pl-inline")).to_be_visible()
        act(page, "back")
        page.evaluate("loaderProbe.releaseAll('upload')")
        expect(page.locator(".pl-inline")).to_have_count(0)
        expect(page.locator(".planet-home")).to_be_visible()
        results.append("Navigating away removes pending upload state without affecting the destination.")

        act(page, "showcase-forum")
        act(page, "forum-new")
        article = page.locator('form[data-form="forum-post"]')
        photos = article.locator('input[name="articleImages"]')
        start = page.evaluate("loaderProbe.operations.upload.length")
        photos.set_input_files([png("red"), png("blue")])
        expect(page.locator(".pl-inline")).to_contain_text("正在处理配图")
        page.evaluate("i=>loaderProbe.release('upload',i)", start)
        page.wait_for_function("n=>loaderProbe.operations.upload.length===n", arg=start+2)
        expect(article.locator('[type="submit"]')).to_be_disabled()
        page.evaluate("i=>loaderProbe.release('upload',i)", start+1)
        expect(article.locator(".article-photos img")).to_have_count(2)
        expect(article.locator('[type="submit"]')).to_be_enabled()
        expect(page.locator(".pl-inline")).to_have_count(0)
        results.append("A two-photo article batch waits for both real encodes and places both images in its draft.")
        page.close()
        browser.close()
    assert not errors, errors
    report = {"status":"passed", "checked_at":datetime.now(timezone.utc).isoformat(),
              "checks":results, "animation_positions":poses, "page_errors":errors}
    (out / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "ui/previews/planet-loader")
    run(parser.parse_args().out)
