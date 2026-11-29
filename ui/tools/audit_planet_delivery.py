"""Verify the final deliverables agree; capture real Chrome font usage by role."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
from verify_planet_release import SUITES

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / 'ui'
OUT = UI / 'previews/planet-release'
HTML = ROOT / '灵感星球-首页预览.html'
PREVIEW = 'http://127.0.0.1:8791/'


def data(path):
    return json.loads(path.read_text('utf-8'))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def mobile_review(digest):
    base = UI / 'previews/planet-polish-r7'
    for name, field in [('feed/results.json','html_sha256'), ('after/geometry.json','build_sha256'),
                        ('after/surfaces.json','html_sha256'), ('controls/controls.json','htmlSHA256'),
                        ('mascot/contexts.json','input'), ('type/results.json','htmlSha256')]:
        assert data(base / name)[field] == digest, name
    geom = data(base / 'after/geometry.json')['checks']
    assert len(geom) == 60 and all(not row['issues'] for row in geom.values())
    inset = data(base / 'insets/insets.json')
    assert inset['injectedStyle'] is None
    assert len(inset['viewports']) == 9 and all(row['htmlSha256'] == digest for row in inset['viewports'])
    standard = next(row for row in inset['viewports'] if row['viewport'] == [390,844])
    normal = next(s for s in standard['cases'] if s['inset'] == 0)
    motion = data(base / 'motion/glyph-motion.json')
    assert motion['candidate']['sha256'] == digest
    assert sha((base / 'motion' / motion['comparison']['file']).read_bytes()) == motion['comparison']['sha256']
    routes = motion['candidate']['routes']
    assert set(routes) == {'home','discover','forum','mine'}
    assert all(row['label_max_displacement_px'] == 0 and row['distinct_painted_crops'] > 1 for row in routes.values())
    return dict(geometry_states=len(geom),inset_viewports=len(inset['viewports']),
                normal_390_bottom_gap_css_px=normal['geometry']['gap'], normal_390_label_empty_pixel_rows=normal['pixels']['emptyRowsBelowLabelInkLeftToRight'],
                stationary_labels=list(routes), touch_comparison=motion['comparison']['sha256'])


def fonts():
    result = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
        page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        page.goto(HTML.as_uri())
        page.wait_for_function("!document.querySelector('.app').inert")
        client = page.context.new_cdp_session(page)
        client.send('DOM.enable')
        client.send('CSS.enable')

        def collect(label, selector, expected, require_all=False):
            el = page.locator(selector).first
            el.wait_for(state='visible')
            page.evaluate('document.fonts.ready')
            doc = client.send('DOM.getDocument')['root']['nodeId']
            node = client.send('DOM.querySelector', {'nodeId': doc, 'selector': selector})['nodeId']
            used = client.send('CSS.getPlatformFontsForNode', {'nodeId': node})['fonts']
            custom = {f['familyName'] for f in used if f['isCustomFont'] and f['glyphCount']}
            assert set(expected) & custom, (label, expected, used)
            if require_all:
                assert all(f['isCustomFont'] for f in used) and set(expected) <= custom, (label, used)
            result[label] = dict(fonts=used, **el.evaluate(
                "el => {const s=getComputedStyle(el); return {size:s.fontSize,weight:s.fontWeight,lineHeight:s.lineHeight}}"))

        body_faces = ('Jianz Interface','Jianz Interface Text')
        collect('首页标题', '.planet-hero h2', ('Planet Display',), True)
        collect('作品名称', '.r6-feed .planet-work-title h2 button', ('Planet Editions',), True)
        collect('作品介绍', '.planet-feature-copy>p', body_faces)
        collect('试用计量', '.r6-feed-metric', ('Planet Figures',))
        collect('主行动按钮', '.planet-hero .planet-cta', ('Planet Round', *body_faces))
        collect('底部导航', '.dockbtn[data-id="0"] span', ('Planet Round',), True)
        page.locator('button[data-act="tab"][data-id="2"]:visible').first.click()
        page.locator('button[data-act="forum-thread"]').first.click()
        collect('文章标题', '.com-thread .social-card h2', ('Planet Editions',), True)
        collect('文章正文', '.com-thread .social-text', body_faces)
        from compose_path import choose_work
        choose_work(page)
        collect('发布表单标签', '.com-fields label.field', ('Planet Round', *body_faces))
        browser.close()
    return result


def main():
    html = HTML.read_bytes()
    digest = sha(html)
    assert html == (ROOT / '见作-手机交互预览.html').read_bytes()
    with urlopen(PREVIEW, timeout=5) as response:
        assert html == response.read()
    web = data(UI / 'dist/planet/manifest.json')
    apk = data(OUT / 'android.json')
    signature = data(OUT / 'android-signature.json')
    portrait = data(OUT / 'android-portrait.json')
    assert web['source_sha256'] == apk['embeddedSHA256'] == digest
    web_zip = UI / 'dist/planet' / web['archive']['path']
    apk_file = ROOT / 'android-preview/out' / apk['apk']
    assert sha(web_zip.read_bytes()) == web['archive']['sha256']
    assert sha(apk_file.read_bytes()) == apk['apkSHA256'] == signature['apkSHA256']
    assert portrait['status'] == 'passed' and portrait['installedApkMatchesLocal'] and portrait['apkSHA256'] == apk['apkSHA256']
    for shot in (portrait['screenshot'], portrait['detailScreenshot']):
        assert shot['pixels'][1] > shot['pixels'][0] and sha((OUT / shot['file']).read_bytes()) == shot['sha256']
    keys = re.compile(rb'sk-[a-zA-Z0-9_-]{28,}')
    with ZipFile(web_zip) as packed, ZipFile(apk_file) as native:
        assert set(packed.namelist()) == set(web['files'])
        for name in packed.namelist():
            raw = packed.read(name)
            assert sha(raw) == web['files'][name]['sha256'] and not keys.search(raw), name
        assert native.read('assets/index.html') == html
        assert not any(keys.search(native.read(n)) for n in native.namelist())
    assert not keys.search(html)
    pages = set(data(UI / 'art-direction/pages.json'))
    checks = data(UI / 'art-direction/gallery/audit.json')
    assert {c['key'] for c in checks if not c['key'].startswith('asset-')} == pages-{'home'}
    assert pages == {p.stem for p in (OUT/'screens').glob('*.png')}
    captures = {n: sha((OUT / 'screens' / (n+'.png')).read_bytes()) for n in sorted(pages)}
    assert len(set(captures.values())) == len(pages)
    reading = data(OUT / 'reading.json')
    assert reading['standalone_sha256'] == digest
    assert all(captures[n] == r['sha256'] for n,r in reading['screens'].items())
    home = data(UI / 'previews/planet-home/verification.json')
    account = data(OUT / 'account.json')
    for report in (home, account):
        assert report['status'] == 'passed' and not report.get('errors') and not report.get('page_errors')
        assert datetime.fromisoformat(report['checked_at']).timestamp() >= HTML.stat().st_mtime
    for suite in SUITES:
        record = data(OUT / 'regression' / (suite + '.json'))
        assert record['status'] == 'passed' and record['html_sha256'] == digest
    for name,field in [('planet-forum-timeline/after/timeline','htmlSha256'),
                       ('planet-spacing/after/geometry','html_sha256'),
                       ('planet-interaction/scrollnav','preview_sha256'),
                       ('planet-interaction/verification','html_sha256'),('planet-interaction/dock-stability','preview_sha256'),
                       ('planet-search/search','html_sha256')]:
        assert data(UI/'previews'/(name+'.json'))[field]==digest,name
    revision = data(UI/'art-direction/interaction-r3/audit.json')
    assert revision['html_sha256'] == digest and revision['reviewed_4k_candidates']==9
    assert set(revision['current_build']) == {'search-input','compose','dock-stability'} and set(revision['current_build'].values()) == {'passed'}
    captured_fonts = fonts()
    mobile = mobile_review(digest)
    result = dict(checked_at=datetime.now(timezone.utc).isoformat(),status='passed',
                  html_sha256=digest,web_archive=web['archive']['sha256'],
                  android_archive=apk['apkSHA256'], android_portrait=portrait['screenshot']['pixels'], serving_exact_html=True,
                  reviewed_groups=len(checks), reviewed_candidates=sum(len(g['candidates']) for g in checks),
                  interaction_revision=revision, suites=list(SUITES),
                  captured_screens=captures, runtime_typography=captured_fonts, mobile_review_r7=mobile,
                  credential_check='No matching service key in either standalone HTML, deployed ZIP members or APK members.')
    tmp = OUT / 'delivery.tmp'
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
    tmp.replace(OUT / 'delivery.json')
    print(f'PASS {len(captures)} screenshots, {len(captured_fonts)} real type roles, {len(SUITES)} suites, identical shipped HTML.')


if __name__ == '__main__':
    main()
