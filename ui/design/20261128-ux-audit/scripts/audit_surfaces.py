"""Observe common routes without submitting forms or changing the product."""
import json
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / 'ui/previews/ux-audit-20261128/surfaces'


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    results, errors = {}, []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=True, args=['--no-proxy-server'])
        context = browser.new_context(viewport={'width':390,'height':844}, reduced_motion='reduce')
        page = context.new_page()
        page.set_default_timeout(6000)
        page.on('pageerror',lambda error:errors.append(str(error)))

        def ready():
            page.evaluate('document.fonts.ready')
            page.wait_for_function("() => !document.querySelector('.planet-loader,.app[inert]')")
            page.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')

        def act(action, ident=None):
            selector=f'button[data-act="{action}"]'
            if ident is not None:
                selector+=f'[data-id="{ident}"]'
            page.locator(selector+':visible').first.click()
            ready()

        def record(name):
            ready()
            result=page.evaluate("""() => {
              const root=document.querySelector('.planet-app'),main=root.querySelector('main');
              const box=e=>{if(!e)return null;const r=e.getBoundingClientRect();return {top:r.top,bottom:r.bottom,height:r.height,width:r.width}};
              const text=e=>e?.textContent.trim();
              return {page:root.dataset.page,title:text(main.querySelector('h1')),main:box(main),scrollHeight:main.scrollHeight,
                scrollTop:main.scrollTop,forumSection:main.querySelector('.com-forum')?.dataset.section,
                headings:[...main.querySelectorAll('h1,h2,h3')].map(text),
                controls:[...main.querySelectorAll('button')].map(e=>({text:text(e),label:e.getAttribute('aria-label'),action:e.dataset.act,box:box(e)})),
                inputs:[...main.querySelectorAll('input:not([type=hidden]),textarea,select')].map(e=>({tag:e.tagName,name:e.name,required:e.required,type:e.type,box:box(e)})),
                bodyText:main.innerText};
            }""")
            page.screenshot(path=OUT/(name+'.png'),animations='disabled')
            results[name]=result
            (OUT/'observations.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
            print(name+': '+str(result['page']),flush=True)

        page.goto('http://127.0.0.1:8792/app')
        ready()
        act('tab','2')
        record('01-forum')
        act('forum-tab','messages')
        record('02-forum-messages')
        act('tab','0')
        page.locator('.planet-discussion [data-act=showcase-forum]').click()
        record('03-discussion-gate-after-messages')
        act('forum-tab','community')
        act('forum-thread',page.locator('[data-act=forum-thread]').first.get_attribute('data-id'))
        record('04-thread')
        act('back')
        act('forum-new')
        record('05-article-editor')
        page.locator('main').evaluate('e=>e.scrollTop=e.scrollHeight')
        record('06-article-editor-bottom')
        act('back')
        act('tab','3')
        record('07-mine')
        act('settings')
        record('08-settings')
        act('back')
        act('profile')
        record('09-profile-editor')
        act('back')
        act('tab','0')
        act('inbox')
        record('10-home-bell-destination')
        act('back')
        page.locator('.dock-publish[data-act=compose-menu]').click()
        page.locator('[data-compose-route=publish]').click()
        record('11-publish-work-top')
        page.locator('main').evaluate('e=>e.scrollTop=e.scrollHeight')
        record('12-publish-work-bottom')
        act('back')
        page.locator('.r6-feed-lead [data-act=open]').first.click()
        record('13-work-detail-top')
        page.locator('main').evaluate('e=>e.scrollTop=520')
        record('14-work-detail-middle')
        results['errors']=errors
        browser.close()
    (OUT/'observations.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    summary={name:{k:v for k,v in value.items() if k in ('page','title','forumSection','scrollHeight','main','headings')} for name,value in results.items() if isinstance(value,dict)}
    print(json.dumps(summary,ensure_ascii=True,indent=2))


if __name__=='__main__':
    run()
