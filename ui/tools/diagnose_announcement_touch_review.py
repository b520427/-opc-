"""Capture native swipe followed by intentional tap without source modifications."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


OUT = Path(__file__).resolve().parents[1] / 'previews/home-announcement-carousel-20261128/touch-review.json'


def run():
    result = {'url': 'http://127.0.0.1:8792/app', 'trials': []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe', args=['--no-proxy-server'])
        for delay in (0, 400):
            context = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, reduced_motion='reduce')
            page = context.new_page()
            page.goto(result['url'])
            page.wait_for_function("!document.querySelector('.app').inert && !document.querySelector('.planet-loader') && document.fonts.status==='loaded'")
            page.evaluate("""() => {
              window.touchReview=[];
              const label=n=>n?{tag:n.tagName,cls:typeof n.className==='object'?n.className.baseVal:n.className,act:n.dataset?.act,connected:n.isConnected,inert:!!n.closest?.('[inert]')}:null;
              const host=document.querySelector('.planet-announcements');
              for(const type of ['pointerdown','pointermove','pointerup','pointercancel','mousedown','mouseup','click','touchstart','touchmove','touchend']){
                document.addEventListener(type,event=>{
                  window.touchReview.push({type,phase:'capture',time:performance.now(),target:label(event.target),x:event.clientX,y:event.clientY,pointerId:event.pointerId,pointerType:event.pointerType,index:host.dataset.index,defaultPrevented:event.defaultPrevented});
                },true);
                document.addEventListener(type,event=>{
                  window.touchReview.push({type,phase:'bubble',time:performance.now(),target:label(event.target),x:event.clientX,y:event.clientY,pointerId:event.pointerId,pointerType:event.pointerType,index:host.dataset.index,defaultPrevented:event.defaultPrevented});
                });
              }
            }""")
            cdp = context.new_cdp_session(page)
            box = page.locator('.planet-announcement-viewport').bounding_box()
            y = box['y'] + 64
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': 310, 'y': y}]})
            for x in (280, 240, 195, 135):
                cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y}]})
                page.wait_for_timeout(25)
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            expect(page.locator('.planet-announcements')).to_have_attribute('data-index', '1')
            if delay:
                page.wait_for_timeout(delay)
            page.locator('.planet-announcement-slide:not([inert]) .planet-cta').tap()
            page.wait_for_timeout(120)
            result['trials'].append(page.evaluate("""delay => ({delay,dialogOpen:document.querySelector('#planet-compose-sheet').open,index:document.querySelector('.planet-announcements').dataset.index,events:window.touchReview})""", delay))
            context.close()
        browser.close()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    run()
