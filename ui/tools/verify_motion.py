import io
import json
import os
import time
from pathlib import Path
from functools import partial
from threading import Thread
from tempfile import TemporaryDirectory
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
HTML=ROOT/'见作-手机交互预览.html'
OUT=ROOT/'ui'/'previews'

class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass

def verify(url):
    chrome=os.environ.get('CHROME_BIN','C:/Program Files/Google/Chrome/Application/chrome.exe')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=chrome,headless=True,args=['--no-proxy-server'])
        ctx=browser.new_context(viewport={'width':390,'height':844},color_scheme='light',device_scale_factor=1,has_touch=True,is_mobile=True)
        page=ctx.new_page();page.set_default_timeout(5000);errs=[];page.on('pageerror',lambda err:errs.append(str(err)));page.goto(url)
        def a(action,ident=None):
            selector=f'[data-act="{action}"]'+(f'[data-id="{ident}"]' if ident is not None else '')
            page.locator(selector+':visible').first.click()
        def idle(slot):
            page.wait_for_function('target=>{const m=document.querySelector(".marker"),w=m.getBoundingClientRect().width;return Math.abs(new DOMMatrixReadOnly(getComputedStyle(m).transform).m41/w-target)<.00008}',arg=slot)
        def slot():return page.locator('.marker').evaluate('m=>new DOMMatrixReadOnly(getComputedStyle(m).transform).m41/m.getBoundingClientRect().width')
        def weights():return page.evaluate('()=>[document.body,document.querySelector("h1"),document.querySelector(".exhibit-title"),document.querySelector(".dockbtn[aria-current]")].map(n=>Number(getComputedStyle(n).fontWeight))')
        page.evaluate('document.fonts.ready');assert page.locator('main .exhibit').is_visible()
        light=weights();page.emulate_media(color_scheme='dark');dark=weights();assert [x-y for x,y in zip(light,dark)]==[40,0,0,40],(light,dark)
        assert page.locator('body').evaluate('n=>getComputedStyle(n).backgroundColor')=='rgb(18, 28, 25)';page.emulate_media(color_scheme='light')
        assert page.locator('body').evaluate('n=>getComputedStyle(n).backgroundColor')=='rgb(247, 248, 244)'
        assert 'tabular-nums' in page.locator('.exhibit-switch').first.evaluate('n=>getComputedStyle(n).fontVariantNumeric')
        box=page.locator('.track').bounding_box();step=box['width']/4;left=box['x']+step/2;y=box['y']+box['height']/2
        point=lambda i:(left+step*i,y)
        page.mouse.move(*point(0));page.mouse.down();page.mouse.move(*point(2.2),steps=10);assert abs(slot()-2.2)<.03;assert page.locator('[data-route=home]').get_attribute('aria-current')=='page'
        page.mouse.move(*point(.72),steps=5);assert abs(slot()-.72)<.03;page.mouse.up();idle(1);assert page.locator('[data-route=discover]').get_attribute('aria-current')=='page'
        trace=page.evaluate('''async()=>{const m=document.querySelector('.marker'),sample=()=>new DOMMatrixReadOnly(getComputedStyle(m).transform).m41/m.getBoundingClientRect().width;
          document.querySelector('[data-route=mine]').click();let out=[],deadline=performance.now()+1800;do{await new Promise(requestAnimationFrame);out.push(sample())}while(performance.now()<deadline&&Math.abs(out.at(-1)-3)>.00008);return out}''')
        assert all(1-.002<=v<=3.002 for v in trace) and all(b+.0002>=a for a,b in zip(trace,trace[1:])),trace
        assert abs(trace[-1]-3)<.003 and len(set(round(v,3) for v in trace))>4
        pair=page.evaluate('''async()=>{const m=document.querySelector('.marker'),sample=()=>new DOMMatrixReadOnly(getComputedStyle(m).transform).m41/m.getBoundingClientRect().width;
          document.querySelector('[data-route=home]').click();while(sample()>2.6)await new Promise(requestAnimationFrame);let prev=sample();document.querySelector('[data-route=forum]').click();return [prev,sample()]}''');assert abs(pair[0]-pair[1])<.006;idle(2)
        page.mouse.move(*point(2));page.mouse.down();page.mouse.move(*point(1.15),steps=7);page.locator('.track').dispatch_event('pointercancel',{'pointerId':1,'isPrimary':True,'pointerType':'mouse'});page.mouse.up();idle(2);assert page.locator('[data-route=forum]').get_attribute('aria-current')=='page'
        a('tab','1');idle(1);page.get_by_role('searchbox',name='搜索作品').focus();
        page.wait_for_function("()=>{const s=getComputedStyle(document.querySelector('.searchform')).boxShadow;return s.includes('1.5px inset')&&s.includes('3px')}");assert page.locator('input[name=q]').evaluate("n=>getComputedStyle(n).outlineStyle")== 'none'
        a('filters');panel=page.locator('#jz-filters');page.wait_for_function("document.querySelector('dialog').dataset.phase==='open'");assert page.locator('main').evaluate("n=>getComputedStyle(n).overflowY")=='hidden'
        head=panel.locator('[data-choice=type] .choice-head');head.click();assert head.get_attribute('aria-expanded')=='true';opts=panel.get_by_role('radiogroup',name='作品类型');radio=opts.get_by_role('radio',name='全部类型',exact=True);radio.focus();page.keyboard.press('ArrowDown');assert opts.get_by_role('radio',name='智能体',exact=True).get_attribute('aria-checked')=='true'
        assert panel.locator('[data-choice=college] .choice-collapse').get_attribute('inert') is not None
        assert panel.locator('[data-choice=type] .choice-collapse').evaluate("n=>getComputedStyle(n).display==='grid' && getComputedStyle(n).transitionProperty.includes('grid-template-rows')")
        assert panel.locator('#jz-apply').inner_text()=='查看 1 件作品';page.keyboard.press('Escape');panel.wait_for(state='hidden');assert page.locator('.projectrow').count()==6;assert page.evaluate("document.activeElement.dataset.act==='filters'")
        a('quick-type','安卓应用');assert page.locator('.projectrow').count()==1;a('quick-type','安卓应用');a('ask');a('suggest','做一张招新海报');stream=page.locator('.stream-char');assert stream.count()>6
        timing=stream.nth(1).evaluate('n=>{const s=getComputedStyle(n),a=n.getAnimations()[0];return [s.animationDuration,s.animationDelay,s.animationTimingFunction,a?.effect.getKeyframes()[0].filter]}');assert timing[:3]==['0.09s','0.03s','cubic-bezier(0.215, 0.61, 0.355, 1)'] and timing[3]=='blur(6px)',timing
        a('back');a('open','field');a('like','field');like=page.locator('[data-act=like]');assert like.get_attribute('aria-pressed')=='true';a('like','field');assert like.get_attribute('aria-pressed')=='false'
        page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{window.__copied=text}}})")
        copy=page.locator('[data-act=copy][data-kind=brief]');copy.click();page.wait_for_function("document.querySelector('[data-kind=brief]').hasAttribute('data-copied')");assert '石迹手记' in page.evaluate('window.__copied');start=time.perf_counter()
        page.wait_for_function("!document.querySelector('[data-kind=brief]').hasAttribute('data-copied')",timeout=4700);elapsed=time.perf_counter()-start;assert 2.3<=elapsed<=3.6,elapsed
        assert copy.get_attribute('aria-label')=='复制简介';page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw new Error('test denial')}}})");copy.click();assert page.get_by_role('alert').last.inner_text().startswith('复制未完成');assert not copy.get_attribute('data-copied')
        page.emulate_media(reduced_motion='reduce');a('tab','1');a('tab','1');a('ask');a('suggest','整理野外实习记录');assert page.locator('.stream-char').count()==0;assert '石迹手记' in page.locator('.reply-line').inner_text();idle(1)
        assert not errs,errs
        print('PASS: measured light/dark weights',light,dark,'; drag follows touch and interrupted tap retains position; no target overshoot; cancel retained original data; grid folding, keyboard, stream timings',timing,'; copy feedback lifetime',round(elapsed,3),'s; denial and reduced motion verified.')
        ctx.close();browser.close()

def demo(url):
    from datetime import datetime,timezone,timedelta
    chrome=os.environ.get('CHROME_BIN','C:/Program Files/Google/Chrome/Application/chrome.exe')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=chrome,headless=True,args=['--no-proxy-server']);p=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,color_scheme='light');p.set_default_timeout(4000)
        t=datetime(2026,11,21,10,0,0,tzinfo=timezone.utc);p.clock.install(time=t);p.clock.pause_at(t+timedelta(seconds=1));p.goto(url);p.evaluate('document.fonts.ready'); frames=[]; durations=[]
        def frame(ms=50):
            p.clock.run_for(ms);frames.append(Image.open(io.BytesIO(p.screenshot(type='png'))).convert('RGB').resize((312,675),Image.Resampling.LANCZOS));durations.append(ms)
        def click(selector):p.locator(selector).evaluate('e=>e.click()')
        frame(450);box=p.locator('.track').bounding_box();w=box['width']/4;left=box['x']+w/2;y=box['y']+box['height']/2;p.mouse.move(left,y);p.mouse.down()
        for slot in [.12,.32,.56,.86,1.19,1.49,1.76,1.99,2.15,2.05,1.83,1.55,1.31,1.12,1.04]:
            p.mouse.move(left+w*slot,y);frame(45)
        p.mouse.up()
        for _ in range(8):frame(45)
        frame(350);click('[data-act=filters]');
        for _ in range(9):frame(45)
        click('[data-choice=college] [data-value="艺术学院"]');frame(110);frame(200);click('#jz-apply');
        for _ in range(9):frame(45)
        frame(650);assert p.locator('.projectrow').count()==1
        frames[0].save(OUT/'交互实录.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=True,disposal=2)
        print('Captured browser interaction:',len(frames),'frames;', (OUT/'交互实录.gif').stat().st_size,'bytes');browser.close()

if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        (Path(tmp)/'index.html').write_bytes(HTML.read_bytes())
        with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=tmp)) as server:
            thread=Thread(target=server.serve_forever,daemon=True);thread.start();url='http://127.0.0.1:'+str(server.server_port)+'/'
            try:verify(url);demo(url)
            finally:server.shutdown();thread.join()
