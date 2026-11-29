"""Independent read-only viewport audit of the served announcement carousel."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


OUT = Path(__file__).resolve().parents[1] / 'previews/home-announcement-carousel-20261128'
SIZES = [(473, 685), (390, 844), (320, 568)]


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'url': 'http://127.0.0.1:8792/app', 'reduced_motion': 'reduce', 'viewports': []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe', args=['--no-proxy-server'])
        for width, height in SIZES:
            context = browser.new_context(viewport={'width': width, 'height': height}, is_mobile=True, has_touch=True, reduced_motion='reduce')
            page = context.new_page()
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(report['url'])
            page.wait_for_function("!document.querySelector('.app').inert && !document.querySelector('.planet-loader') && document.fonts.status==='loaded'")
            expect(page.locator('.planet-announcements')).to_be_visible()
            page.screenshot(path=str(OUT / f'layout-{width}.png'), full_page=True)
            entry = {'width': width, 'height': height, 'slides': []}
            entry['header'] = page.evaluate("""() => {
              const rect = element => {const r=element.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}};
              const items=[...document.querySelectorAll('.planet-header button:not(.planet-selection-ink button)')].map(button=>({label:button.textContent.trim()||button.getAttribute('aria-label'),...rect(button)}));
              const main=document.querySelector('main'),home=document.querySelector('.planet-home');
              return {items,windowOverflow:document.documentElement.scrollWidth>innerWidth,mainOverflow:main.scrollWidth>main.clientWidth,homeOverflow:home.scrollWidth>home.clientWidth,header:rect(document.querySelector('.planet-header')),announcements:rect(document.querySelector('.planet-announcements')),discussion:rect(document.querySelector('.planet-discussion'))};
            }""")
            entry['overflow_detail'] = page.evaluate("""() => {
              const home=document.querySelector('.planet-home');
              const result={before:{scrollWidth:home.scrollWidth,clientWidth:home.clientWidth,overflowX:getComputedStyle(home).overflowX,scrollLeft:home.scrollLeft}};
              home.scrollLeft=50;result.scrollLeftAfterAttempt=home.scrollLeft;
              const style=document.createElement('style');style.textContent='.planet-home::before{display:none!important}';document.head.append(style);
              result.withoutDecoration={scrollWidth:home.scrollWidth,clientWidth:home.clientWidth};style.remove();
              return result;
            }""")
            for index in range(3):
                page.locator(f'[data-announcement-page="{index}"]').click()
                expect(page.locator('.planet-announcements')).to_have_attribute('data-index', str(index))
                page.evaluate("() => document.fonts.ready")
                page.screenshot(path=str(OUT / f'layout-{width}-slide-{index + 1}.png'), full_page=True)
                entry['slides'].append(page.evaluate("""index => {
                  const slide=document.querySelectorAll('.planet-announcement-slide')[index];
                  const rect = element => {const r=element.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}};
                  const title=slide.querySelector('h2'),copy=slide.querySelector('.planet-hero-copy'),button=slide.querySelector('.planet-cta'),art=slide.querySelector('.planet-hero-art'),caption=slide.querySelector('.planet-hero-copy>p');
                  const titleRange=document.createRange();titleRange.selectNodeContents(title);
                  const textBoxes=[...titleRange.getClientRects()].map(r=>({x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height}));
                  const intersect=(a,b)=>Math.max(0,Math.min(a.right,b.right)-Math.max(a.x,b.x))*Math.max(0,Math.min(a.bottom,b.bottom)-Math.max(a.y,b.y));
                  const a=rect(art),b=rect(button),c=rect(caption),s=rect(slide);
                  return {index,title:title.textContent,slide:s,copy:rect(copy),button:b,art:a,caption:c,textBoxes,titleScrollOverflow:title.scrollWidth>title.clientWidth,buttonScrollOverflow:button.scrollWidth>button.clientWidth,captionScrollOverflow:caption.scrollWidth>caption.clientWidth,ctaArtOverlap:intersect(a,b),captionArtOverlap:intersect(a,c),titleArtOverlap:textBoxes.reduce((sum,box)=>sum+intersect(box,a),0),activeInert:slide.inert,otherSlidesInert:[...document.querySelectorAll('.planet-announcement-slide')].every((node,i)=>i===index||node.inert),imageLoaded:slide.querySelector('img').complete&&slide.querySelector('img').naturalWidth>0};
                }""", index))
            entry['pageerrors'] = errors
            report['viewports'].append(entry)
            context.close()
        browser.close()
    (OUT / 'layout-review.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({'viewports': [{'width': row['width'], 'header': row['header'], 'overflow_detail': row['overflow_detail'], 'pageerrors': row['pageerrors']} for row in report['viewports']]}, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    run()
