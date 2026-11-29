"""Read-only native-touch boundary checks against the served homepage."""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


OUT = Path(__file__).resolve().parents[1] / 'previews/home-announcement-carousel-20261128/touch-boundaries-report.json'
URL = 'http://127.0.0.1:8792/app'


def run():
    report = {'url': URL, 'checks': [], 'page_errors': [], 'result': 'PASS'}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='C:/Program Files/Google/Chrome/Application/chrome.exe', args=['--no-proxy-server'])
        for case in ('vertical_pan', 'out_and_return', 'single_tap', 'swipe_then_first_tap'):
            context = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, reduced_motion='reduce')
            page = context.new_page()
            page.on('pageerror', lambda error: report['page_errors'].append(str(error)))
            page.goto(URL)
            page.wait_for_function("!document.querySelector('.app').inert && !document.querySelector('.planet-loader') && document.fonts.status==='loaded'")
            if case != 'swipe_then_first_tap':
                page.locator('[data-announcement-page="1"]').click()
            page.evaluate("""() => {
              window.touchBoundaryEvents=[];window.touchBoundaryClicks=0;
              const label=node=>node?{tag:node.tagName,act:node.closest?.('[data-act]')?.dataset.act,inert:!!node.closest?.('[inert]')}:null;
              for(const type of ['pointerdown','pointermove','pointerup','pointercancel','touchstart','touchend','click']) {
                document.addEventListener(type,event=>{
                  const cta=event.target.closest?.('.planet-announcement-slide .planet-cta');
                  if(type==='click'&&cta)window.touchBoundaryClicks++;
                  window.touchBoundaryEvents.push({type,phase:'capture',target:label(event.target),x:event.clientX,y:event.clientY,trusted:event.isTrusted,detail:event.detail,defaultPrevented:event.defaultPrevented,time:performance.now()});
                },true);
                document.addEventListener(type,event=>window.touchBoundaryEvents.push({type,phase:'bubble',target:label(event.target),trusted:event.isTrusted,detail:event.detail,defaultPrevented:event.defaultPrevented,time:performance.now()}));
              }
            }""")
            cdp = context.new_cdp_session(page)

            def touch(kind, x=None, y=None):
                points = [] if kind in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y}]
                cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': points})

            def move(x, y):
                touch('touchMove', x, y)
                page.wait_for_timeout(30)

            if case == 'swipe_then_first_tap':
                box = page.locator('.planet-announcement-viewport').bounding_box()
                y = box['y'] + 64
                touch('touchStart', 310, y)
                for x in (280, 240, 195, 135):
                    move(x, y)
                touch('touchEnd')
                expect(page.locator('.planet-announcements')).to_have_attribute('data-index', '1')

            cta = page.locator('.planet-announcement-slide:not([inert]) .planet-cta')
            box = cta.bounding_box()
            x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
            touch('touchStart', x, y)
            if case == 'vertical_pan':
                for dy in (-15, -35, -65):
                    move(x, y + dy)
            elif case == 'out_and_return':
                excursion = box['width'] / 2 + 18
                for dx in (18, excursion, 18, 0):
                    move(x + dx, y)
            touch('touchEnd')
            page.wait_for_timeout(650)
            actual = page.evaluate("""() => ({dialogOpen:document.querySelector('#planet-compose-sheet').open,clickCount:window.touchBoundaryClicks,index:document.querySelector('.planet-announcements').dataset.index,events:window.touchBoundaryEvents})""")
            expected_open = case in ('single_tap', 'swipe_then_first_tap')
            actual['case'] = case
            actual['expectedOpen'] = expected_open
            actual['passed'] = actual['dialogOpen'] == expected_open and actual['clickCount'] == int(expected_open)
            actual['compensationClick'] = any(event['type'] == 'click' and event['target'].get('act') == 'compose-menu' and event['detail'] == 0 and not event['trusted'] for event in actual['events'])
            actual['touchEndPrevented'] = any(event['type'] == 'touchend' and event['phase'] == 'bubble' and event['defaultPrevented'] for event in actual['events'])
            if expected_open and actual['dialogOpen']:
                page.locator('.planet-compose-cancel').tap()
                expect(page.locator('#planet-compose-sheet')).not_to_be_visible()
                actual['focusRestored'] = cta.evaluate('button=>document.activeElement===button')
                actual['passed'] = actual['passed'] and actual['focusRestored'] and actual['compensationClick'] and actual['touchEndPrevented']
            if not actual['passed']:
                report['result'] = 'FAIL'
            report['checks'].append(actual)
            context.close()
        browser.close()
    if report['page_errors']:
        report['result'] = 'FAIL'
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({'result': report['result'], 'checks': [{key: value for key, value in row.items() if key != 'events'} for row in report['checks']], 'page_errors': report['page_errors']}, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    run()
