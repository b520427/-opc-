"""Record actual pointer/focus/click routing without modifying product source."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright


OUT = Path(__file__).resolve().parents[1] / 'previews/home-announcement-carousel-20261128/click-review.json'


def run():
    report = {'url': 'http://127.0.0.1:8792/app', 'attempts': []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe', args=['--no-proxy-server'])
        for touch in (False, True):
            page = browser.new_page(viewport={'width': 473, 'height': 685}, is_mobile=touch, has_touch=touch, reduced_motion='reduce')
            page.goto(report['url'])
            page.wait_for_function("!document.querySelector('.app').inert && !document.querySelector('.planet-loader') && document.fonts.status==='loaded'")
            version = page.evaluate("""() => ({stableIcons:document.querySelectorAll('.planet-announcement-play,.planet-announcement-pause').length,refreshReplacesIcon:document.scripts[document.scripts.length-2]?.textContent.includes('button.innerHTML=rotationIcon()')})""")
            page.evaluate("""() => {
              window.clickReview=[];
              const label=node=>node?{tag:node.tagName,cls:typeof node.className==='object'?node.className.baseVal:node.className,rotation:!!node.closest?.('[data-announcement-rotation]'),connected:node.isConnected}:null;
              const host=document.querySelector('.planet-announcements');
              for(const type of ['pointerenter','pointerdown','mousedown','focusin','pointerup','mouseup','click']){
                document.addEventListener(type,event=>{
                  if(!host.contains(event.target))return;
                  window.clickReview.push({type,phase:'capture',target:label(event.target),paused:host.dataset.rotation,running:host.dataset.running,active:label(document.activeElement)});
                  queueMicrotask(()=>window.clickReview.push({type,phase:'microtask',target:label(event.target),paused:host.dataset.rotation,running:host.dataset.running,active:label(document.activeElement)}));
                },true);
              }
              const observer=new MutationObserver(records=>{for(const record of records){if(record.type==='childList'&&record.target.closest?.('[data-announcement-rotation]'))window.clickReview.push({type:'icon-mutation',removed:[...record.removedNodes].map(label),added:[...record.addedNodes].map(label)});}});
              observer.observe(host,{childList:true,subtree:true});
            }""")
            page.emulate_media(reduced_motion='no-preference')
            page.locator('[data-announcement-page="0"]').click()
            page.evaluate('window.clickReview=[]')
            button = page.locator('[data-announcement-rotation]')
            if touch:
                button.tap()
            else:
                button.click()
            result = page.evaluate("""() => ({rotation:document.querySelector('.planet-announcements').dataset.rotation,running:document.querySelector('.planet-announcements').dataset.running,index:document.querySelector('.planet-announcements').dataset.index,events:window.clickReview})""")
            report['attempts'].append({'touch': touch, 'served_version': version, **result})
            page.close()
        browser.close()
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    run()
