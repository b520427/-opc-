"""Read-only navigation audit. Uses a new ephemeral Chrome context only."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / 'previews/ux-audit-20261128/navigation'
OUT.mkdir(parents=True, exist_ok=True)
observations = []

def record(page, name):
    state = page.evaluate("""() => ({page:document.querySelector('#jz-pocket-062').dataset.page,
      active:document.querySelector('.dockbtn[aria-current]')?.dataset.id,
      scrollTop:document.querySelector('main').scrollTop,
      depth:document.querySelector('main').dataset.depth,
      viewKey:document.querySelector('main').dataset.viewKey,
      historyLength:history.length,
      historyState:history.state, url:location.href,
      selected:[...document.querySelectorAll('main [aria-pressed=true]')].map(x=>x.textContent.trim()),
      headings:[...document.querySelectorAll('main h1,main h2')].map(x=>x.textContent.trim()),
      resultsTop:document.querySelector('.planet-home-results')?.getBoundingClientRect().top,
      resultText:document.querySelector('main')?.innerText.slice(0,2000)})""")
    observations.append({'name':name, **state})
    page.screenshot(path=str(OUT / (name + '.png')))
    (OUT / 'observations.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'name':name, **state}, ensure_ascii=True), flush=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
    context = browser.new_context(viewport={'width':390,'height':844}, reduced_motion='reduce')
    context.route('**/*', lambda route: route.abort() if route.request.method not in ['GET','HEAD'] else route.continue_())
    page = context.new_page()
    page.goto('http://127.0.0.1:8792/app')
    page.wait_for_function("document.querySelector('.planet-home-results') !== null")
    record(page,'01-home')
    page.locator('[data-act=home-mode][data-id=new]').click()
    record(page,'02-home-new')
    page.locator('main [data-act=filters]').click()
    page.locator('dialog [data-choice=college] [data-value="艺术学院"]').click()
    page.locator('dialog button[type=submit]').click()
    page.wait_for_function("document.querySelector('#jz-pocket-062').dataset.page==='discover' && !document.querySelector('dialog[open]')")
    record(page,'03-home-filter-jumps-plaza')
    page.locator('.dockbtn[data-act=tab][data-id="0"]').click()
    record(page,'04-return-home-filter-not-reflected')
    page.locator('[data-act=home-mode][data-id=rank]').click()
    record(page,'05-home-rank')
    page.locator('.dockbtn[data-act=tab][data-id="1"]').click()
    page.locator('main [data-act=open]').first.click()
    record(page,'06-detail-under-plaza')
    page.locator('[data-act=back]').first.click()
    record(page,'07-back-to-plaza')
    page.locator('main [data-act=open]').first.click()
    page.locator('main [data-act=review]').first.click()
    record(page,'08-nested-review-history')
    page.go_back()
    page.wait_for_timeout(150)
    record(page,'09-browser-back-to-detail')
    page.go_forward()
    page.wait_for_timeout(150)
    record(page,'10-browser-forward')
    (OUT / 'observations.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2),encoding='utf-8')
    context.close()
    browser.close()
