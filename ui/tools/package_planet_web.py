"""Package the current offline preview. Use --verify to test the ZIP at a nested HTTP URL."""
import argparse
import base64
import hashlib
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from threading import Thread
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / '灵感星球-首页预览.html'
OUT = ROOT / 'ui/dist/planet'
ASSET_TABLES = {'jz-art', 'planet-assets-data'}
INLINE = re.compile(r'<(script|style)\b([^>]*)>(.*?)</\1\s*>', re.I | re.S)
FONT_URL = re.compile(r'url\((["\']?)data:font/woff2;base64,([A-Za-z0-9+/=]+)\1\)')
ASSET_PATH = re.compile(r'assets/[0-9a-f]{64}\.(?:js|css|webp|woff2)\Z')
ARCHIVE = 'planet-web.zip'
MANIFEST = 'manifest.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_atomic(target, data):
    with NamedTemporaryFile(dir=target.parent, suffix='.tmp', delete=False) as temp:
        temporary = Path(temp.name)
        try:
            temp.write(data)
        except BaseException:
            temp.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def source_json(data):
    # Script elements always terminate at a literal </script>, even for non-JavaScript types.
    return json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('<', r'\u003c')


def split_page(original):
    assets, image_tables, seen_json = {}, {}, set()
    blocks = {'css': 0, 'js': 0, 'fonts': 0}

    def add(content, suffix):
        name = f'assets/{digest(content)}.{suffix}'
        assets[name] = content
        return name

    def font(match):
        data = base64.b64decode(match[2], validate=True)
        if not data.startswith(b'wOF2'):
            raise ValueError('Invalid WOFF2 font in embedded stylesheet')
        blocks['fonts'] += 1
        path = add(data, 'woff2')
        return f'url("{Path(path).name}")'

    def replace(match):
        tag, attrs, body = match.groups()
        if tag == 'style' and not attrs.strip():
            blocks['css'] += 1
            css = FONT_URL.sub(font, body)
            # A tiny SVG data URL is permitted for code-native shapes such as
            # the navigation contour. Raster assets and fonts stay external.
            if 'data:font/' in css or re.search(r'data:image/(?!svg\+xml)', css):
                raise ValueError('Unsupported embedded asset in CSS')
            return f'<link rel="stylesheet" href="{add(css.encode(), "css")}">'
        if tag == 'script' and not attrs.strip():
            blocks['js'] += 1
            return f'<script src="{add(body.encode(), "js")}"></script>'
        meta = dict(re.findall(r'([a-zA-Z-]+)="([^"]*)"', attrs))
        if tag != 'script' or meta.get('type') != 'application/json' or not meta.get('id'):
            raise ValueError(f'Unsupported inline element: {tag}{attrs}')
        key = meta['id']
        if key in seen_json:
            raise ValueError(f'Duplicate inline JSON id: {key}')
        seen_json.add(key)
        value = json.loads(body)
        if key in ASSET_TABLES:
            mapped = {}
            for label, embedded in value.items():
                prefix = 'data:image/webp;base64,'
                if not isinstance(embedded, str) or not embedded.startswith(prefix):
                    raise ValueError(f'Unsupported embedded image: {key}/{label}')
                content = base64.b64decode(embedded[len(prefix):], validate=True)
                if content[:4] != b'RIFF' or content[8:12] != b'WEBP':
                    raise ValueError(f'Invalid WebP: {key}/{label}')
                mapped[label] = add(content, 'webp')
            image_tables[key] = mapped
            value = mapped
        return f'<script{attrs}>{source_json(value)}</script>'

    html = INLINE.sub(replace, original.decode('utf-8'))
    if blocks['css'] != 1 or blocks['js'] != 1 or not blocks['fonts'] or ASSET_TABLES != image_tables.keys():
        raise ValueError('Preview layout differs from the expected inline build')
    if 'data:image/webp;base64,' in html or 'data:font/woff2;base64,' in html:
        raise ValueError('Index still contains embedded presentation assets')
    favicon = image_tables['planet-assets-data']['campus-ai']
    html = html.replace('</head>', f'<link rel="icon" type="image/webp" href="{favicon}"></head>', 1)
    return {'index.html': html.encode('utf-8'), **assets}


class QuietHandler(SimpleHTTPRequestHandler):
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.woff2': 'font/woff2',
    }

    def log_message(self, *_):
        pass


def verify_archive(archive, expected):
    from playwright.sync_api import expect, sync_playwright

    with TemporaryDirectory(prefix='planet-web-check-') as tmp:
        site_key = 'preview/campus/planet'
        serving = Path(tmp) / site_key
        serving.mkdir(parents=True)
        with ZipFile(archive) as zipped:
            if sorted(zipped.namelist()) != sorted(expected):
                raise ValueError('ZIP inventory differs from the staged site')
            for name, data in expected.items():
                extracted = zipped.read(name)
                if extracted != data:
                    raise ValueError(f'ZIP bytes differ from staged content: {name}')
                target = serving / name
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(extracted)
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=tmp)) as server:
            origin = f'http://127.0.0.1:{server.server_port}'
            site = f'{origin}/{site_key}/'
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                http = build_opener(ProxyHandler({}))
                for name, data in expected.items():
                    with http.open(site + name, timeout=5) as response:
                        if response.read() != data:
                            raise ValueError(f'Served bytes differ: {name}')
                        modified = response.headers['Last-Modified']
                    conditional = Request(site + name, headers={'If-Modified-Since': modified})
                    try:
                        with http.open(conditional, timeout=5):
                            raise ValueError(f'Expected a conditional 304 response: {name}')
                    except HTTPError as error:
                        error.close()
                        if error.code != 304:
                            raise
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
                    page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
                    page.set_default_timeout(7000)
                    errors, http_errors, external = [], [], []
                    page.on('pageerror', lambda err: errors.append(str(err)))
                    page.on('requestfailed', lambda req: errors.append(f'{req.url} {req.failure}'))
                    page.on('response', lambda res: http_errors.append((res.url, res.status)) if res.status >= 400 else None)
                    page.on('request', lambda req: external.append(req.url) if urlsplit(req.url).scheme in ('http', 'https') and not req.url.startswith(site) else None)
                    page.goto(site)
                    home = page.locator('.planet-feature')
                    expect(home).to_be_visible()
                    page.evaluate('document.fonts.ready')
                    assert home.locator('img').first.evaluate('im => im.complete && im.naturalWidth > 0')
                    page.locator('.dockbtn[data-act=tab][data-id="1"]').click()
                    page.locator('main button[data-act=global-search]').click()
                    page.locator('main [name=q]').fill('校园智能助手')
                    page.locator('form[data-form=search] [type=submit]').click()
                    match = page.locator('.search-results [data-act=open][data-id=campus-ai]')
                    expect(match).to_be_visible()
                    match.click()
                    expect(page.locator('.detailtitle h2')).to_have_text('校园智能助手')
                    page.locator('#jz-actions [data-act=experience]').click()
                    page.locator('form[data-form=trial] [type=submit]').click()
                    expect(page.locator('.demoout')).to_contain_text('非实时教务数据')
                    page.locator('main button[data-act=back]').click()
                    expect(page.locator('.detailtitle h2')).to_be_visible()
                    browser.close()
                    if errors or http_errors or external:
                        raise RuntimeError(f'Browser verification failed: {errors=} {http_errors=} {external=}')
            finally:
                server.shutdown()
                thread.join(timeout=3)
    return {'deployment_path': '/' + site_key + '/', 'http_files_verified': len(expected),
            'conditional_304_verified': len(expected), 'page_errors': errors, 'http_errors': http_errors,
            'offsite_or_outside_mount_requests': external, 'flows': ['home', 'search', 'detail', 'experience', 'back']}


def package(verify):
    source = SOURCE.read_bytes()
    files = split_page(source)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'assets').mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUT, prefix='.pack-') as tmp:
        archive = Path(tmp) / ARCHIVE
        with ZipFile(archive, 'w') as zipped:
            for name in sorted(files):
                item = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                item.create_system = 3
                item.external_attr = 0o100644 << 16
                zipped.writestr(item, files[name], compress_type=ZIP_DEFLATED, compresslevel=9)
        report = verify_archive(archive, files) if verify else None
        metadata = {
            'source_file': SOURCE.name, 'source_sha256': digest(source),
            'deployment': 'Extract the ZIP into the chosen directory on a static web host. Serve the directory URL ending in /. All asset URLs are relative.',
            'recommended_cache_control': {'index.html': 'no-cache', 'assets/*': 'public, max-age=31536000, immutable'},
            'archive': {'path': ARCHIVE, 'bytes': archive.stat().st_size, 'sha256': digest(archive.read_bytes())},
            'files': {name: {'bytes': len(content), 'sha256': digest(content)} for name, content in sorted(files.items())},
            'verification': report,
        }
        if SOURCE.read_bytes() != source:
            raise RuntimeError('Standalone HTML changed during packaging. Rerun against the completed build.')
        old_manifest = OUT / MANIFEST
        old_files = json.loads(old_manifest.read_text(encoding='utf-8'))['files'] if old_manifest.is_file() else {}
        for name, content in files.items():
            if name != 'index.html':
                target = OUT / name
                if not target.exists() or target.read_bytes() != content:
                    write_atomic(target, content)
        write_atomic(OUT / 'index.html', files['index.html'])
        archive.replace(OUT / ARCHIVE)
        write_atomic(old_manifest, (json.dumps(metadata, indent=2, ensure_ascii=False) + '\n').encode())
        # Retire only generated assets from the previous local export.
        for name in old_files.keys() - files.keys():
            if ASSET_PATH.fullmatch(name):
                (OUT / name).unlink(missing_ok=True)
    print(f'{len(files)} deployment files, index {len(files["index.html"]):,} B, ZIP {metadata["archive"]["bytes"]:,} B')
    if report:
        print('PASS archived bytes, nested HTTP mount, conditional caching, search, detail, trial and back')
    print(OUT)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='Exercise the packaged web app using local Chrome and Playwright.')
    package(parser.parse_args().verify)
