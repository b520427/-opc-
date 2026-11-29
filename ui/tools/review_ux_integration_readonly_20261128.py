"""Read-only final task-surface and iframe review of the existing integration build."""
import hashlib
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'ui/previews/ux-flow-20261128/integration/灵感星球-首页预览.html'
OUT = ROOT / 'ui/previews/ux-flow-20261128/final-readonly'


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'build':str(BUILD),'sha256':hashlib.sha256(BUILD.read_bytes()).hexdigest(),'views':{},'frames':{},'pageerrors':[]}
    payload = BUILD.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_GET(self):
            path = self.path.split('?')[0]
            if path == '/app':
                content = payload
            else:
                src = 'http://127.0.0.1:8792/app' if path == '/live' else '/app'
                sandbox = ' sandbox="allow-scripts allow-forms allow-popups allow-modals"' if path == '/sandbox' else ''
                content = ('<!doctype html><meta charset="utf-8"><title>Read-only iframe check</title>'
                           '<style>body{margin:0}iframe{display:block;border:0;width:390px;height:844px}</style>'
                           f'<iframe title="App preview" src="{html.escape(src)}"{sandbox}></iframe>').encode()
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(content)))
            self.end_headers()
            self.wfile.write(content)

    server = ThreadingHTTPServer(('127.0.0.1',0),Handler)
    worker = Thread(target=server.serve_forever,daemon=True);worker.start()
    origin = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome',headless=True,args=['--no-proxy-server'])
            context = browser.new_context(viewport={'width':390,'height':844},reduced_motion='reduce')
            page = context.new_page()
            page.set_default_timeout(6000)
            page.on('pageerror',lambda error:report['pageerrors'].append(str(error)))

            def route(name):
                page.wait_for_function('(name)=>document.querySelector(".planet-app")?.dataset.page===name',arg=name)

            def act(action,ident=None):
                sel = f'button[data-act="{action}"]' + (f'[data-id="{ident}"]' if ident is not None else '')
                page.locator(sel+':visible').first.click()

            def record(name):
                page.evaluate('document.fonts.ready')
                report['views'][name] = page.evaluate("""() => {
                  const root=document.querySelector('.planet-app'),main=document.querySelector('main');
                  const head=main.querySelector('h1'),headStyle=head&&getComputedStyle(head);
                  const box=node=>{const b=node.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};
                  return {page:root.dataset.page,viewport:innerWidth,clientWidth:main.clientWidth,scrollWidth:main.scrollWidth,
                    title:head?.textContent,titleVisible:headStyle?.clipPath==='none'&&head.getBoundingClientRect().width>10,
                    mascots:[...main.querySelectorAll('.pr-mascot,.ac-setting-scene,.pr-stage')].filter(n=>n.getBoundingClientRect().height>0).length,
                    back:[...main.querySelectorAll('[data-act=back]')].map(box),
                    input:[...main.querySelectorAll('input:not([type=hidden]),textarea')].map(n=>({font:getComputedStyle(n).fontSize,...box(n)}))};
                }""")
                page.screenshot(path=OUT/(name+'.png'),animations='disabled')
                assert report['views'][name]['scrollWidth'] <= report['views'][name]['clientWidth']+1, report['views'][name]

            for width in [390,320]:
                page.set_viewport_size({'width':width,'height':844})
                page.goto(origin+'/app');route('home')
                act('tab','3');act('settings');route('settings');record(f'settings-{width}')
                assert report['views'][f'settings-{width}']['mascots']==0
                act('password');route('password');record(f'password-{width}')
                act('back');route('settings');act('back');route('mine');act('tab','1')
                act('global-search');route('search');record(f'search-input-{width}')
                page.locator('input[name=q]').fill('学院');page.locator('input[name=q]').press('Enter');route('search-results');record(f'search-results-{width}')
                assert report['views'][f'search-results-{width}']['mascots']==0
                page.locator('main [data-act=open]').first.click();route('detail');record(f'detail-{width}')
                act('review');route('review');record(f'review-{width}')
                assert report['views'][f'review-{width}']['mascots']==0
                assert report['views'][f'review-{width}']['titleVisible']
                assert all(node['height']>=44 and node['width']>=44 for node in report['views'][f'review-{width}']['back'])
                page.go_back();route('detail');page.go_forward();route('review')
            for wrapper in ['frame','sandbox','live']:
                page.set_viewport_size({'width':473,'height':900})
                page.goto(origin+'/'+wrapper)
                iframe = page.frame_locator('iframe')
                expect(iframe.locator('.planet-home')).to_be_visible()
                iframe.locator('.dockbtn[data-act=tab][data-id="1"]').click()
                iframe.locator('main [data-act=global-search]').click()
                expect(iframe.locator('input[name=q]')).to_be_visible()
                report['frames'][wrapper]={'loaded':True,'searchReachable':True,'url':page.frames[1].url}
                page.screenshot(path=OUT/f'iframe-{wrapper}.png',animations='disabled')
            assert not report['pageerrors'], report['pageerrors']
            context.close();browser.close()
    finally:
        server.shutdown();server.server_close()
        (OUT/'observations.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'views':len(report['views']),'frames':report['frames'],'pageerrors':report['pageerrors'],'sha256':report['sha256']},ensure_ascii=True),flush=True)


if __name__ == '__main__':
    run()
