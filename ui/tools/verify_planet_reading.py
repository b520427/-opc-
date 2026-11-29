"""Verify the released, offline HTML and capture its 15 reading and search states."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / '灵感星球-首页预览.html'
OUT = ROOT / 'ui/previews/planet-release'
SCREENS = OUT / 'screens'
WIDTHS = [320, 390, 480]
VIEWPORT = {'width': 390, 'height': 844}
STATES = (
    'home-latest', 'home-rank', 'filters', 'search', 'search-results', 'search-empty',
    'detail', 'detail-dossier', 'review', 'experience', 'experience-result',
    'experience-android', 'experience-link', 'experience-sample', 'feedback',
)


def verify():
    page_specs = json.loads((ROOT / 'ui/art-direction/pages.json').read_text(encoding='utf-8'))
    assert set(STATES) <= page_specs.keys()
    page_hash = hashlib.sha256(PAGE.read_bytes()).hexdigest()
    SCREENS.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUT) as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
        page = browser.new_page(viewport=VIEWPORT, device_scale_factor=2, reduced_motion='reduce')
        page.set_default_timeout(7000)
        errors, requests = [], []
        screenshots = {}
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda request: requests.append(request.url)
                if request.url.startswith(('http:', 'https:')) else None)
        main = page.locator('main')

        def act(action, ident=None):
            selector = f'button[data-act="{action}"]'
            if ident is not None:
                selector += f'[data-id="{ident}"]'
            page.locator(selector + ':visible').first.click()

        def form(kind):
            return page.locator(f'form[data-form="{kind}"]')

        def submit(kind):
            form(kind).locator('[type=submit]').click()

        def field(name):
            return main.locator(f'[name="{name}"]')

        def route(name):
            expect(page.locator('.planet-app')).to_have_attribute('data-page', name)

        def capture(name, scroll_to_top=True):
            # Let the real confirmation toast dismiss before photographing another page.
            page.locator('#jz-toast').wait_for(state='hidden')
            page.evaluate('document.fonts.ready')
            if scroll_to_top:
                main.evaluate('e => e.scrollTop = 0')
            for width in WIDTHS:
                page.set_viewport_size({'width': width, 'height': VIEWPORT['height']})
                content, available = main.evaluate('e => [e.scrollWidth, e.clientWidth]')
                assert content <= available + 1, (name, width, content, available)
            page.set_viewport_size(VIEWPORT)
            filename = Path(tmp) / f'{name}.png'
            page.screenshot(path=filename, animations='disabled')
            screenshots[name] = {
                'file': f'screens/{filename.name}',
                'sha256': hashlib.sha256(filename.read_bytes()).hexdigest(),
            }

        page.goto(PAGE.as_uri())
        route('home')
        act('home-mode', 'new')
        expect(page.locator('.release-line')).to_have_count(9)
        capture('home-latest')
        act('home-mode', 'rank')
        board = page.locator('.board-list .projectrow')
        expect(board).to_have_count(9)
        expect(board.first).to_contain_text('校园智能助手')
        expect(board.first).to_contain_text('23000 人')
        capture('home-rank')
        act('home-days', '30')
        act('home-rank', 'rise')
        expect(board).to_have_count(4)

        act('tab', '1')
        act('global-search')
        capture('search')
        field('q').fill('月球快递分拣台')
        submit('search')
        expect(main.locator('.pr-empty')).to_be_visible()
        expect(field('q')).to_have_value('月球快递分拣台')
        capture('search-empty')
        act('reset-search')
        act('search-term', '整理野外实习记录')
        expect(main.locator('.pr-match')).to_have_count(1)
        expect(main.locator('.pr-match-note')).to_contain_text('匹配标签 · 野外、实习')
        capture('search-results')
        act('open', 'field')
        route('detail')
        capture('detail')
        main.locator('[data-reading-jump="pr-dossier"]').click()
        assert page.evaluate('document.activeElement.id') == 'pr-dossier'
        heading = main.locator('#pr-dossier').bounding_box()
        back = main.locator('.pr-nav [data-act=back]').bounding_box()
        assert 0 <= back['y'] < heading['y'], (back, heading)
        capture('detail-dossier', scroll_to_top=False)
        print('PASS home lists, search and dossier navigation', flush=True)

        act('review', 'field')
        field('text').fill('能保留原始笔记，未记录的岩性也标出来了。')
        act('rate', '4')
        capture('review')
        act('back')
        act('review', 'field')
        expect(field('text')).to_have_value('能保留原始笔记，未记录的岩性也标出来了。')
        expect(form('review').locator('[data-id="4"]')).to_have_attribute('aria-pressed', 'true')
        expect(main.locator('.pr-counter')).to_have_text(f'{len(field("text").input_value())} / 500')
        submit('review')
        route('detail')
        expect(main.locator('.comment').first).to_contain_text('未记录的岩性')

        act('experience', 'field')
        route('experience')
        sample = field('sample').input_value()
        assert '岩性未记录' in sample
        capture('experience')
        submit('trial')
        result = main.locator('.pr-output .demoout').inner_text()
        assert '待核实' in result and sample in result and '保留原文' in result
        capture('experience-result')
        act('feedback', 'field')
        expect(field('input')).to_have_value(sample)
        assert field('actual').input_value().splitlines() == result.splitlines()
        form('feedback').locator('.choice-head').click()
        page.get_by_role('radio', name='复测通过', exact=True).click()
        capture('feedback')
        act('back')
        act('feedback', 'field')
        expect(form('feedback').locator('.choice-current')).to_have_text('复测通过')
        submit('feedback')
        act('back')
        route('detail')
        latest = main.locator('#pr-feedback').locator('../..').locator('details').first
        expect(latest).to_contain_text('复测通过')
        latest.locator('summary').click()
        expect(latest).to_contain_text(sample)
        print('PASS review drafts, submitted review, sample result and versioned feedback', flush=True)

        act('tab', '0')
        act('home-mode', 'new')
        act('open', 'voice')
        act('experience', 'voice')
        expect(main.locator('.demoout')).to_contain_text('.apk')
        assert not main.locator('a.external-work').count()
        capture('experience-android')
        act('tab', '1')
        route('discover')
        act('filters')
        page.locator('[data-choice=college]').get_by_role('radio', name='艺术学院', exact=True).click()
        expect(page.locator('#jz-apply')).to_have_text('查看 2 件作品')
        capture('filters')
        act('cancel-filters')
        route('discover')
        expect(main.locator('.plaza-grid .piece')).to_have_count(9)
        act('filters')
        page.locator('[data-choice=college]').get_by_role('radio', name='艺术学院', exact=True).click()
        submit('filters')
        expect(main.locator('.plaza-grid .piece')).to_have_count(2)

        from compose_path import choose_work
        choose_work(page)
        for name, value in {
            'title': '小组复习清单', 'short': '整理本周小组复习任务', 'desc': '将复习任务按科目整理。',
            'sample': '整理本周复习任务', 'expected': '按科目分组列出任务',
        }.items():
            field(name).fill(value)
        submit('publish')
        route('detail')
        work_id = page.locator('#jz-actions [data-act=experience]').get_attribute('data-id')
        act('experience', work_id)
        expect(main.locator('.pr-sample .demoout').last).to_have_text('按科目分组列出任务')
        capture('experience-sample')
        act('back')
        act('edit-work', work_id)
        field('url').fill('https://example.org/campus-tool')
        submit('edit-work')
        route('detail')
        act('experience', work_id)
        expect(main.locator('a.external-work')).to_have_attribute('href', 'https://example.org/campus-tool')
        expect(main.locator('.feedback-button')).to_have_attribute('data-kind', 'url')
        capture('experience-link')
        print('PASS Android demo, filter cancel/apply, published sample and registered external link', flush=True)
        assert not errors, errors
        assert not requests, requests
        assert set(screenshots) == set(STATES)
        browser.close()

        report = {
            'verified_at': datetime.now(timezone.utc).isoformat(),
            'standalone': PAGE.name, 'standalone_sha256': page_hash,
            'viewport_css_pixels': VIEWPORT, 'device_scale_factor': 2,
            'overflow_checked_widths': WIDTHS, 'page_errors': errors,
            'external_requests': requests, 'screens': screenshots,
        }
        for name in STATES:
            (Path(tmp) / f'{name}.png').replace(SCREENS / f'{name}.png')
        output = Path(tmp) / 'reading.json'
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        output.replace(OUT / 'reading.json')
    print(f'PASS {len(STATES)} offline states. {OUT / "reading.json"}')


if __name__ == '__main__':
    verify()
