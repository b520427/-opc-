"""Combined creation regression. All publishing is ephemeral and local-only."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'ui/previews/ux-flow-20261128/creation-integrated'
BUILD=ROOT/'ui/previews/ux-flow-20261128/integration/灵感星球-首页预览.html'
KEY='jianz.workspace.v1'
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jMkkAAAAASUVORK5CYII=')


def run(url):
    OUT.mkdir(parents=True,exist_ok=True)
    checks,errors,requests=[],[],[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True,args=['--no-proxy-server'])
        context=browser.new_context(viewport={'width':390,'height':844},reduced_motion='reduce')
        context.route('**/*',lambda r:r.abort() if r.request.method not in ['GET','HEAD'] else r.continue_())
        page=context.new_page()
        page.set_default_timeout(7000)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.on('request',lambda request:requests.append(request.url) if request.method not in ['GET','HEAD'] else None)
        def ready():
            page.wait_for_function("()=>document.querySelector('.planet-app[data-page]')&&!document.querySelector('.planet-loader,.app[inert]')")
        def route(name):
            expect(page.locator('.planet-app')).to_have_attribute('data-page',name)
            ready()
        def act(action,ident=None):
            selector=f'[data-act="{action}"]'+(f'[data-id="{ident}"]' if ident is not None else '')
            page.locator(selector+':visible').first.click();ready()
        def publish():
            page.locator('.dock-publish[data-act=compose-menu]').click()
            page.locator('[data-compose-route=publish]').click();route('publish')
        def snap():
            return page.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',KEY)
        page.goto(url);ready();publish()
        page.locator('[name=title]').fill('联合验收作品')
        page.locator('[name=short]').fill('隔离本机测试，不向远端发布')
        page.locator('[name=desc]').fill('验证刷新恢复、成功发布和草稿清理。')
        page.locator('[name=url]').fill('https://example.invalid/local-test')
        page.locator('[name=upload]').set_input_files({'name':'fixture.png','mimeType':'image/png','buffer':PNG})
        expect(page.locator('.cover-upload-state')).to_have_text('已选择，可更换')
        page.wait_for_function('(key)=>JSON.parse(localStorage.getItem(key))?.creation?.drafts?.[0]?.fields.title==="联合验收作品"',arg=KEY)
        page.screenshot(path=OUT/'01-publish.png',animations='disabled')
        page.reload();ready();publish()
        expect(page.locator('[name=title]')).to_have_value('联合验收作品')
        expect(page.locator('[name=url]')).to_have_value('https://example.invalid/local-test')
        expect(page.locator('#jz-cover-preview')).to_be_visible()
        checks.append('combined build restores work text, URL and cover after refresh')
        assert '必填' in page.locator('[data-choice=college] .choice-head').inner_text()
        for width in [320,390,473,1018]:
            page.set_viewport_size({'width':width,'height':844})
            assert page.locator('main').evaluate('m=>m.scrollWidth<=m.clientWidth+1'),width
        page.set_viewport_size({'width':390,'height':844})
        page.locator('form[data-form=publish] [type=submit]').click();route('detail')
        expect(page.locator('.detailtitle h2')).to_have_text('联合验收作品')
        assert len(snap()['creation']['drafts'])==0,snap()['creation']
        assert len(snap()['own'])==1
        checks.append('local-only publish succeeds and durable text/cover draft is removed')
        page.locator('.ux-work-more summary').click()
        act('edit-work');route('edit-work')
        page.locator('[name=title]').fill('联合验收已修改')
        page.locator('form[data-form=edit-work] [type=submit]').click();route('detail')
        expect(page.locator('.detailtitle h2')).to_have_text('联合验收已修改')
        assert len(snap()['creation']['drafts'])==0
        page.reload();ready();act('tab','3');act('desk-mode','works')
        expect(page.locator('.profile-items .name')).to_have_text('联合验收已修改')
        act('desk-mode','drafts');expect(page.locator('.content-draft')).to_have_count(0)
        checks.append('edit succeeds and old draft stays absent after refresh')
        act('desk-mode','articles');act('forum-new');route('newpost')
        page.locator('[name=title]').fill('联合验收文章草稿')
        page.locator('[name=text]').fill('隔离浏览器中的未发布文章。')
        page.reload();ready();act('tab','3');act('desk-mode','drafts')
        expect(page.locator('.content-draft-copy strong')).to_have_text('联合验收文章草稿')
        page.screenshot(path=OUT/'02-article-draft.png',animations='disabled')
        page.locator('[data-content-act=resume]').click();route('newpost')
        expect(page.locator('[name=title]')).to_have_value('联合验收文章草稿')
        expect(page.locator('[name=text]')).to_have_value('隔离浏览器中的未发布文章。')
        act('back');route('mine')
        page.locator('[data-content-act=delete]').click()
        page.locator('[data-content-act=cancel-delete]').click()
        expect(page.locator('.content-draft')).to_have_count(1)
        page.locator('[data-content-act=delete]').click()
        page.locator('[data-content-act=confirm-delete]').click()
        page.reload();ready();act('tab','3');act('desk-mode','drafts')
        expect(page.locator('.content-draft')).to_have_count(0)
        checks.append('article draft survives refresh, resumes, cancels deletion and persists confirmed deletion')
        publish()
        page.evaluate("() => {Storage.prototype.setItem=function(){throw new Error('isolated-storage-failure')}}")
        page.locator('[name=title]').fill('存储失败测试草稿')
        expect(page.locator('[data-draft-save-state]')).to_have_attribute('data-failed','')
        expect(page.locator('[data-draft-save-state]')).to_have_text('未保存，请勿关闭页面')
        protected=page.evaluate("() => {const event=new Event('beforeunload',{cancelable:true});window.dispatchEvent(event);return event.defaultPrevented}")
        assert protected,'unsaved draft must request leaving protection'
        checks.append('storage failure is visible and unsaved content requests unload protection')
        assert not errors,errors
        assert not requests,requests
        report={'url':url,'checks':checks,'pageerrors':errors,'non_read_requests':requests,'sha256':hashlib.sha256(BUILD.read_bytes()).hexdigest()}
        (OUT/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(report,ensure_ascii=True,indent=2),flush=True)
        context.close();browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default=BUILD.as_uri())
    run(parser.parse_args().url)
