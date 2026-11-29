"""Measure the painted chevron inside its disc on the running homepage."""
import hashlib
import json
from io import BytesIO
from math import hypot
from pathlib import Path
from urllib.request import urlopen

from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'ui/previews/planet-home-cta'
URL = 'http://127.0.0.1:8791/'


def ink_center(png, dpr):
    image = Image.open(BytesIO(png)).convert('RGB')
    w,h = image.size
    cx,cy = w/2,h/2
    # Exclude the outside blue button from the measurement. The interior blue
    # strokes and the white surround are sampled from the actual browser paint.
    points = [(x+.5,y+.5) for y in range(h) for x in range(w)
              if hypot(x+.5-cx,y+.5-cy)<min(w,h)*.40
              and (lambda rgb: rgb[2]-rgb[0]>60 and rgb[0]<160)(image.getpixel((x,y)))]
    assert points, 'no blue stroke inside white badge'
    def center(axis):
        values = [point[axis] for point in points]
        return (max(values)+min(values))/2
    return [(center(0)-cx)/dpr,(center(1)-cy)/dpr]


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    served = urlopen(URL,timeout=5).read()
    assert served == (ROOT/'灵感星球-首页预览.html').read_bytes()
    report = {'html_sha256':hashlib.sha256(served).hexdigest(),'viewports':[]}
    with sync_playwright() as browserkit:
        chrome = browserkit.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        for w,h in [(320,568),(390,844),(438,533),(480,900)]:
            page = chrome.new_page(viewport={'width':w,'height':h},device_scale_factor=2,reduced_motion='reduce')
            page.goto(URL)
            page.wait_for_function("document.querySelector('.planet-hero .planet-cta') && !document.querySelector('.app').inert")
            page.evaluate('document.fonts.ready')
            button = page.get_by_role('button',name='探索精选作品',exact=True)
            icon = button.locator('svg')
            bounds,badge = button.bounding_box(),icon.bounding_box()
            dy = badge['y']+badge['height']/2-bounds['y']-bounds['height']/2
            assert bounds['height']>=44 and abs(dy)<.5
            dx_ink,dy_ink = ink_center(icon.screenshot(),2)
            assert max(abs(dx_ink),abs(dy_ink))<=1,(dx_ink,dy_ink)
            if w==438:
                button.screenshot(path=OUT/'after-438.png')
                page.locator('.planet-hero').screenshot(path=OUT/'hero-after.png')
                # Hit the mark itself to verify SVG descendants activate the button.
                icon.click()
            elif w==390:
                button.focus()
                page.keyboard.press('Enter')
            else:
                button.click()
            expect(page.locator('#jz-pocket-062')).to_have_attribute('data-page','discover')
            report['viewports'].append({'viewport':[w,h],'button_height_css_px':bounds['height'],
                                        'badge_center_y_offset_css_px':dy,'painted_arrow_offset_css_px':[dx_ink,dy_ink],
                                        'destination':'discover'})
            page.close()
        chrome.close()
    report['status']='passed'
    (OUT/'alignment.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf8')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    main()
