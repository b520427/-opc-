"""Focused UX navigation regression; new isolated browser, no submissions."""
import argparse
import json
from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'ui/previews/ux-flow-20261128/integration/灵感星球-首页预览.html'
OUT = ROOT / 'ui/previews/ux-flow-20261128/navigation'


def run(url=None):
    OUT.mkdir(parents=True, exist_ok=True)
    observations, errors = {}, []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=True, args=['--no-proxy-server'])
        context = browser.new_context(viewport={'width':390,'height':844}, reduced_motion='reduce')
        context.route('**/*', lambda route: route.abort() if route.request.method not in ['GET','HEAD'] else route.continue_())
        page = context.new_page()
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.set_default_timeout(7000)

        def ready():
            page.wait_for_function("() => !!document.querySelector('.planet-app') && !document.querySelector('.planet-loader,.app[inert]')")
            page.evaluate('document.fonts.ready')

        def act(action, ident=None):
            selector = f'button[data-act="{action}"]'
            if ident is not None:
                selector += f'[data-id="{ident}"]'
            page.locator(selector+':visible').first.click()
            ready()

        def route(name):
            page.wait_for_function('(name) => document.querySelector(".planet-app").dataset.page === name',arg=name)

        def record(name):
            observations[name] = page.evaluate("""() => ({page:document.querySelector('.planet-app').dataset.page,
              key:document.querySelector('main').dataset.viewKey,depth:document.querySelector('main').dataset.depth,
              historyLength:history.length,state:history.state,url:location.href,
              scroll:document.querySelector('main').scrollTop,text:document.querySelector('main').innerText})""")
            page.screenshot(path=OUT/(name+'.png'),animations='disabled')
            print(name, flush=True)

        page.goto(url or BUILD.as_uri());ready();route('home')
        act('home-mode','new');act('filters')
        page.locator('dialog [data-choice=college] [data-value="艺术学院"]').click()
        page.locator('dialog button[type=submit]').click()
        page.wait_for_function("() => !document.querySelector('dialog[open]')")
        route('home')
        expect(page.locator('[data-act=home-mode][data-id=new]')).to_have_attribute('aria-pressed','true')
        expect(page.locator('.planet-filter')).to_contain_text('1')
        expect(page.locator('.home-filter-summary')).to_contain_text('艺术学院')
        assert page.locator('.planet-home-results [data-act=open]').count() == 2
        record('01-home-filter-in-place')
        act('home-mode','rank')
        expect(page.locator('.home-filter-summary')).to_contain_text('艺术学院')
        assert page.locator('.planet-home-results [data-act=open]').count() == 2
        record('02-home-filter-survives-mode')
        act('tab','2');act('forum-tab','messages');act('tab','0')
        act('home-discussion');route('thread')
        expect(page.locator('h2').first).to_contain_text('二维码')
        record('03-home-discussion-destination')
        act('back');route('home')
        page.locator('[data-announcement-page="2"]').click()
        page.locator('.planet-announcement-slide:not([inert]) [data-act=showcase-forum]').click()
        route('forum')
        expect(page.locator('.forum-tabs [data-id=community]')).to_have_attribute('aria-pressed','true')
        record('04-forum-announcement-destination')
        act('tab','1')
        page.locator('main [data-act=open][data-id=image-studio]').click();route('detail')
        act('review');route('review');record('05-review-history-entry')
        page.go_back();route('detail');record('06-browser-back-detail')
        page.go_forward();route('review');record('07-browser-forward-review')
        act('back');route('detail');record('08-app-back-detail')
        page.go_forward();route('review');record('09-forward-after-app-back')
        act('back');route('detail');act('back');route('discover')
        act('global-search');route('search')
        page.locator('input[name=q]').fill('图像');page.locator('input[name=q]').press('Enter');route('search-results')
        record('10-search-results-route')
        page.locator('main [data-act=open]').first.click();route('detail')
        act('back');route('search-results');record('11-detail-back-results')
        act('back');route('search');record('12-results-back-input')
        expect(page.locator('input[name=q]')).to_have_value('图像')
        act('back');route('discover')
        act('global-search');route('search')
        page.locator('input[name=q]').fill('校园');page.locator('input[name=q]').press('Enter');route('search-results')
        act('edit-search');route('search');expect(page.locator('input[name=q]')).to_have_value('校园')
        record('13-results-edit-query')
        page.go_back();route('discover')
        act('tab','3');act('profile');route('profile')
        page.locator('input[name=name]').fill('导航测试草稿')
        page.go_back()
        expect(page.locator('#ac-profile-leave')).to_be_visible()
        route('profile');record('14-profile-browser-back-guard')
        page.locator('[data-profile-leave=keep]').click()
        expect(page.locator('input[name=name]')).to_have_value('导航测试草稿')
        page.go_back();expect(page.locator('#ac-profile-leave')).to_be_visible()
        page.locator('[data-profile-leave=discard]').click();route('mine');record('15-profile-discard-back')
        # Overlay back dismisses the layer, retaining the same route.
        act('tab','1');page.locator('main [data-act=open]').first.click();route('detail')
        page.locator('[data-work-share]').click()
        expect(page.locator('#planet-share-sheet')).to_be_visible()
        page.go_back()
        expect(page.locator('#planet-share-sheet')).not_to_be_visible()
        route('detail');record('16-browser-back-dismisses-share')
        act('review');route('review')
        page.locator('textarea[name=text]').fill('恢复后仍在的评价草稿')
        act('back');route('detail');page.go_forward();route('review')
        expect(page.locator('textarea[name=text]')).to_have_value('恢复后仍在的评价草稿')
        record('17-forward-restores-form-draft')
        act('back');route('detail');act('back');route('discover')
        act('global-search');route('search')
        page.locator('input[name=q]').fill('学院');page.locator('input[name=q]').press('Enter');route('search-results')
        page.locator('main').evaluate('node=>node.scrollTop=420')
        page.evaluate('() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
        results_scroll=page.locator('main').evaluate('node=>node.scrollTop')
        assert results_scroll > 100, results_scroll
        page.locator('main [data-act=open]').nth(3).click();route('detail')
        act('back');route('search-results')
        returned_scroll=page.locator('main').evaluate('node=>node.scrollTop')
        assert abs(returned_scroll-results_scroll)<3, (returned_scroll,results_scroll)
        record('18-results-scroll-restored')
        act('filters');page.locator('dialog [data-choice=college] [data-value="艺术学院"]').click()
        page.locator('dialog button[type=submit]').click();page.wait_for_function("() => !document.querySelector('dialog[open]')")
        act('edit-search');route('search');expect(page.locator('input[name=q]')).to_have_value('学院')
        page.locator('input[name=q]').press('Enter');route('search-results')
        expect(page.locator('.ux-search-conditions')).to_contain_text('艺术学院')
        assert page.locator('main [data-act=open]').count()==2
        record('19-edit-keeps-result-filters')

        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self,*args):
                pass
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(BUILD.parent)))
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            deep=context.new_page();deep.on('pageerror',lambda error:errors.append(str(error)))
            url=f'http://127.0.0.1:{server.server_port}/{BUILD.name}#work=image-studio'
            deep.goto(url)
            deep.wait_for_function("() => document.querySelector('.planet-app')?.dataset.page==='detail'")
            expect(deep.locator('.detailtitle h2')).to_have_text('图像风格工坊')
            deep.locator('main [data-act=back]').first.click()
            deep.wait_for_function("() => document.querySelector('.planet-app').dataset.page==='discover'")
            deep.go_forward()
            deep.wait_for_function("() => document.querySelector('.planet-app').dataset.page==='detail'")
            expect(deep.locator('.detailtitle h2')).to_have_text('图像风格工坊')
            observations['20-direct-work-link']={'url':deep.url,'page':'detail','forward_restored':True}
            deep.close()
        finally:
            server.shutdown();server.server_close()
        assert not errors, errors
        observations['pageerrors'] = errors
        context.close();browser.close()
    (OUT/'observations.json').write_text(json.dumps(observations,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS: navigation, filters, search route, profile guard and overlay',flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--url')
    run(parser.parse_args().url)
