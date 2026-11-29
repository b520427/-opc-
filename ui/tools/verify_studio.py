"""Exercise version, draft, authorization and migration boundaries through the published HTML."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / '见作-手机交互预览.html'
KEY = 'jianz.workspace.v1'


def verify():
    catalog = json.loads((ROOT / 'ui/src/catalog.json').read_text(encoding='utf-8-sig'))
    field = next(w for w in catalog if w['id'] == 'field')
    chrome = os.environ.get('CHROME_BIN')
    installed = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
    if not chrome and installed.exists():
        chrome = str(installed)
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, args=['--no-proxy-server'])
        page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce', accept_downloads=True)
        page.set_default_timeout(7000)
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))

        def act(name, ident=None):
            selector = f'[data-act="{name}"]' + (f'[data-id="{ident}"]' if ident is not None else '')
            page.locator(selector + ':visible').first.click()

        def fill(name, value):
            page.locator(f'main [name="{name}"]').fill(value)

        def submit(name):
            page.locator(f'form[data-form="{name}"] [type=submit]').click()

        def choose(name, label):
            group = page.locator(f'[data-choice="{name}"]')
            head = group.locator('.choice-head')
            if head.get_attribute('aria-expanded') != 'true':
                head.click()
            group.get_by_role('radio', name=label, exact=True).click()

        def state():
            return page.evaluate('key => JSON.parse(localStorage.getItem(key))', KEY)

        def stats():
            return [int(s.split()[0]) for s in page.locator('.stats dd').all_text_contents()[:2]]

        page.goto(PAGE.as_uri())
        act('tab', '1')
        directory_count=page.locator('.plaza-grid .piece').count()
        assert directory_count==len(catalog)+3
        for apply in (False, True):
            act('filters')
            choose('task', field['task'])
            count = sum(w.get('task') == field['task'] for w in catalog)
            assert f'{count} 件作品' in page.locator('#jz-apply').inner_text()
            if apply:
                submit('filters')
            else:
                act('cancel-filters')
            page.locator('#jz-filters').wait_for(state='hidden')
            assert page.locator('.plaza-grid .piece').count() == (count if apply else directory_count)
        act('open', 'field')
        base_users, base_repeat = stats()
        for actual in ('第一个实测结果', '同一天的第二条结果'):
            act('feedback', 'field')
            fill('actual', actual)
            submit('feedback')
            assert stats() == [base_users + 1, base_repeat]
        act('feedback', 'field')
        fill('actual', '石迹的未提交草稿')
        act('back')
        act('tab', '0')
        act('open', 'campus-ai')
        act('feedback', 'campus-ai')
        assert page.locator('[name=actual]').input_value() == ''
        print('PASS purpose filtering, cancellation, work-specific drafts and daily trial deduplication', flush=True)

        from compose_path import choose_work
        choose_work(page)
        for name, value in {'title':'校园剖面测试册','short':'让同组同学复查记录','desc':'以野外样例验证版本归属', 'sample':'第一版输入','expected':'第一版输出'}.items():
            fill(name, value)
        image = Path(tmp) / 'cover.png'
        Image.new('RGB', (120, 80), (39, 102, 90)).save(image)
        page.locator('[name=upload]').set_input_files(image)
        page.wait_for_function("document.querySelector('#jz-cover-preview').src.startsWith('data:image/jpeg;base64,') && !document.querySelector('main [type=submit]').disabled")
        page.locator('[name=consent]').check()
        submit('publish')
        work = state()['own'][0]
        wid = work['id']
        assert work['coverData'].startswith('data:image/jpeg;base64,') and not work['url']
        act('experience', wid)
        assert '第一版输出' in page.locator('main').inner_text()
        act('feedback', wid)
        fill('actual','第一版需要补记岩性')
        submit('feedback')
        act('back')
        act('feedback', wid)
        fill('actual', '不该带入新版的草稿')
        act('back')
        act('edit-work', wid)
        for name, value in {'version':'2.0','change':'保留待核实项','sample':'第二版输入','expected':'第二版输出'}.items():
            fill(name, value)
        submit('edit-work')
        act('feedback', wid)
        assert page.locator('[name=actual]').input_value() == ''
        assert page.locator('[name=input]').input_value() == '第二版输入'
        assert page.locator('[name=expected]').input_value() == '第二版输出'
        choose('kind', '复测通过')
        fill('actual','第二版包含岩性待核实')
        submit('feedback')
        reports = [f for f in state()['feedback'] if f['work'] == wid]
        assert [r['version'] for r in reports] == ['1.0','2.0']
        assert stats() == [0, 0]
        print('PASS sample-only publication, custom cover, feedback ownership across releases and own-author exclusion', flush=True)

        act('candidate', wid)
        fill('note', '请带原始记录复核')
        fill('due', '2026-12-06')
        choose('status', '待复测')
        submit('guidance')
        act('tab','3')
        act('mentors')
        act('project-card', wid)
        with page.expect_download() as pending:
            act('download-card', wid)
        exported = Path(tmp) / 'export.html'
        pending.value.save_as(exported)
        reader = browser.new_page()
        reader.goto(exported.as_uri())
        text = reader.locator('body').inner_text()
        for expected in ('校园剖面测试册','v1.0','v2.0','第一版需要补记岩性','第二版包含岩性待核实','请带原始记录复核','2026-12-06'):
            assert expected in text, expected
        reader.close()
        act('tab', '3')
        act('open', wid)
        act('edit-work', wid)
        page.locator('[name=consent]').uncheck()
        act('back')
        act('edit-work', wid)
        assert not page.locator('[name=consent]').is_checked()
        submit('edit-work')
        page.reload()
        act('tab','3')
        act('mentors')
        assert '待作者授权导出' in page.locator('main').inner_text()
        assert not page.locator('[data-act=project-card]').count()
        legacy = {k:v for k,v in work.items() if k in ['id','author','title','short','type','college','desc','art','date','tags','heat','rise','reuse','base','count','delivery']}
        legacy['url'] = 'https://example.invalid/legacy'
        page.evaluate('([k,d]) => localStorage.setItem(k, JSON.stringify(d))', [KEY, {'version':1,'own':[legacy],'saved':[wid]}])
        page.reload()
        act('tab','3')
        act('desk-mode','saved')
        act('open',wid)
        assert 'v1.0' in page.locator('.dossier').first.inner_text()
        act('edit-work',wid)
        assert page.locator('[name=version]').input_value() == '1.0'
        assert page.locator('[name=url]').input_value() == legacy['url']
        assert not errors, errors
        print('PASS authorized export reopened, both versions and guidance verified, consent withdrawal and legacy data reload', flush=True)
        browser.close()


if __name__ == '__main__':
    verify()
