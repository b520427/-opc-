"""Regression for distinct search editing/results and the compact browse UI."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'ui/previews/ux-flow-20261128/search'


def run(url):
    OUT.mkdir(parents=True, exist_ok=True)
    errors, checks, layouts = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=True, args=['--no-proxy-server'])
        context = browser.new_context(viewport={'width':390,'height':844}, reduced_motion='reduce')
        page = context.new_page()
        page.set_default_timeout(7000)
        page.on('pageerror', lambda error: errors.append(str(error)))
        root = page.locator('#jz-pocket-062')
        main = page.locator('main')

        def ready():
            page.evaluate('document.fonts.ready')
            page.wait_for_function("() => !document.querySelector('.planet-loader,.app[inert]')")
            page.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')

        def act(action, ident=None):
            selector=f'[data-act="{action}"]'
            if ident is not None:
                selector+=f'[data-id="{ident}"]'
            page.locator(selector+':visible').first.click()
            ready()

        def route(name):
            expect(root).to_have_attribute('data-page', name)
            ready()

        def capture(name):
            ready()
            page.screenshot(path=OUT/(name+'.png'),animations='disabled')

        def search(text):
            field=page.get_by_role('searchbox',name='搜索作品',exact=True)
            field.fill(text)
            field.press('Enter')
            route('search-results')

        page.goto(url)
        ready()
        act('tab','1')
        capture('01-directory')
        act('global-search')
        route('search')
        field=page.get_by_role('searchbox',name='搜索作品',exact=True)
        expect(field).to_be_focused()
        expect(main.locator('.search-results')).to_have_count(0)
        capture('02-input')
        # Do not turn an uncommitted Chinese IME candidate into a result page.
        cdp=context.new_cdp_session(page)
        cdp.send('Input.imeSetComposition',{'text':'石迹','selectionStart':2,'selectionEnd':2})
        field.press('Enter')
        route('search')
        cdp.send('Input.insertText',{'text':'石迹'})
        field.press('Enter')
        route('search-results')
        expect(main.locator('.pr-match')).to_have_count(1)
        expect(main.locator('.pr-match')).to_contain_text('石迹手记')
        expect(page.get_by_role('searchbox')).to_have_count(0)
        checks.append('IME commits before navigation; results have no focused editing input')
        capture('03-results')
        act('search-sort','new')
        expect(main.locator('[data-act=search-sort][data-id=new]')).to_have_attribute('aria-pressed','true')
        act('open','field')
        route('detail')
        act('back')
        route('search-results')
        expect(main.locator('[data-act=search-sort][data-id=new]')).to_have_attribute('aria-pressed','true')
        expect(main.locator('[data-act=open][data-id=field]')).to_be_focused()
        checks.append('detail Back restores search query, sort and focused result')
        act('back')
        route('search')
        expect(field).to_have_value('石迹')
        act('back')
        route('discover')
        checks.append('results -> input -> source is an actual return stack')
        act('global-search')
        search('唐栗')
        expect(main.locator('.pr-match')).to_have_count(2)
        for width in [320,390,473,1018]:
            page.set_viewport_size({'width':width,'height':844})
            ready()
            info=main.evaluate('''m=>({width:m.clientWidth,scrollWidth:m.scrollWidth,
              firstResult:m.querySelector('.pr-match').getBoundingClientRect().top,
              header:m.querySelector('.ux-search-header').getBoundingClientRect().height})''')
            assert info['scrollWidth']<=info['width']+1,(width,info)
            assert info['firstResult']<220,(width,info)
            layouts.append({'viewport':width,**info})
            capture(f'04-results-{width}')
        page.set_viewport_size({'width':390,'height':844})
        act('filters')
        page.locator('#jz-filters [data-choice=college] [data-value="管理学院"]').click()
        page.locator('#jz-apply').click()
        page.locator('#jz-filters').wait_for(state='hidden')
        expect(main.locator('.pr-empty')).to_be_visible()
        expect(root).to_have_attribute('data-page','search-results')
        act('clear-search-filters')
        expect(main.locator('.pr-match')).to_have_count(2)
        checks.append('search filters stay within results; empty state preserves query and can clear filters')
        act('edit-search')
        route('search')
        expect(field).to_have_value('唐栗')
        field.fill('校园')
        expect(main.locator('.pr-match')).to_have_count(0)
        page.locator('.ux-search-submit').click()
        route('search-results')
        expect(main.locator('.pr-match')).to_have_count(1)
        expect(main.locator('.ux-search-query')).to_contain_text('校园')
        checks.append('keyword edit never displays stale results and click Search equals keyboard submission')
        act('edit-search')
        route('search')
        field.fill('完全不存在的作品0987')
        field.press('Enter')
        route('search-results')
        expect(main.locator('.pr-empty')).to_be_visible()
        expect(main.locator('.pr-match')).to_have_count(0)
        act('reset-search')
        route('search')
        expect(field).to_have_value('完全不存在的作品0987')
        checks.append('zero matches do not fabricate a feed; retry retains editable keyword')
        capture('05-retry-input')
        assert not errors,errors
        context.close()
        browser.close()
    report={'url':url,'checks':checks,'layouts':layouts,'errors':errors}
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=True,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default=(ROOT/'ui/previews/ux-flow-20261128/integration/灵感星球-首页预览.html').as_uri())
    run(parser.parse_args().url)
