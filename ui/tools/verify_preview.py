from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import quote
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
PAGE=ROOT/'见作-手机交互预览.html'
IMAGES=ROOT/'ui'/'previews'

class LocalHandler(SimpleHTTPRequestHandler):
    def log_message(self,*_):
        pass

def run(url):
    with sync_playwright() as pw:
        chrome=os.environ.get('CHROME_BIN')
        if not chrome and Path('C:/Program Files/Google/Chrome/Application/chrome.exe').is_file():
            chrome='C:/Program Files/Google/Chrome/Application/chrome.exe'
        browser=pw.chromium.launch(executable_path=chrome,args=['--no-proxy-server'])
        ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,color_scheme='light',is_mobile=True,has_touch=True)
        p=ctx.new_page(); p.set_default_timeout(4500); errors=[]; external=[]
        p.on('pageerror',lambda ex:errors.append(str(ex)))
        p.on('request',lambda req:external.append(req.url) if req.url.startswith(('http://','https://')) and not req.url.startswith(url.split('/'+quote(PAGE.name))[0]+'/') else None)
        def act(name,ident=None):
            sel='[data-act="'+name+'"]'+('[data-id="'+ident+'"]' if ident is not None else '')
            p.locator(sel+':visible').first.click()
        def tab(i): act('tab',str(i))
        def checkpage(page): assert p.locator('#jz-pocket-062').get_attribute('data-page')==page,page
        def submit(name):
            p.locator('form[data-form="'+name+'"] [type=submit]').click()
            if name=='filters': p.locator('#jz-filters').wait_for(state='hidden')
        def pick(name,value):
            group=p.locator('[data-choice="'+name+'"]'); head=group.locator('.choice-head')
            if head.get_attribute('aria-expanded')!='true': head.click()
            group.get_by_role('radio',name=value,exact=True).click()
        def png(name):
            p.evaluate('Promise.all(Array.from(document.images).filter(i=>i.loading!=="lazy"||i.getBoundingClientRect().top<innerHeight).map(i=>i.decode()))')
            p.screenshot(path=str(IMAGES/(name+'.png')),animations='disabled')
        def checkwidth(): assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),p.viewport_size
        p.goto(url);checkpage('home');assert p.locator('.exhibit').count()==1 and p.locator('.piece').count()==4;png('home');checkwidth()
        act('home-mode','best');assert p.locator('.piece').count()==2;act('home-mode','new');assert p.locator('.exhibit-cta').get_attribute('data-id')=='voice';act('home-mode','hot');act('more');assert p.locator('.piece').count()==5
        act('open','field');png('detail');assert p.locator('#jz-actions').is_visible();act('experience','field');submit('trial');assert '待核实' in p.locator('.demoout').inner_text();act('back')
        act('review','field');p.locator('[name=text]').fill('可以核对空栏');submit('review');assert '选择分数' in p.locator('.formerror').inner_text();act('rate','4');submit('review');assert '可以核对空栏' in p.locator('.comment').first.inner_text()
        act('dm','lin');assert '学生认证' in p.locator('.bar').inner_text();p.locator('[name=text]').fill('可否交换样例？');submit('message');assert '交换样例' in p.locator('.bubble.mine').inner_text();act('back')
        act('quote','field');assert p.locator('[name=ref]').input_value()=='field';p.locator('[name=title]').fill('野外实习组队');pick('kind','比赛组队');p.locator('[name=text]').fill('下周现场复测。');submit('forum-post');checkpage('thread');p.locator('[name=text]').fill('带一份样例。');submit('forum-reply');assert '带一份样例' in p.locator('main').inner_text()
        tab(1);checkpage('discover');png('discover');act('rank','rise');assert p.locator('.projectrow').first.get_attribute('data-id')=='poster';act('rank','new');assert p.locator('.projectrow').first.get_attribute('data-id')=='voice';act('rank','hot')
        act('filters');pick('college','艺术学院');assert p.locator('#jz-apply').inner_text()=='查看 1 件作品';assert p.locator('main').evaluate("el=>getComputedStyle(el).overflowY")=='hidden';act('cancel-filters');p.locator('#jz-filters').wait_for(state='hidden');assert p.locator('.projectrow').count()==6
        act('filters');pick('college','地球科学学院');pick('type','智能体');png('filters');submit('filters');assert p.locator('.projectrow').count()==1;act('open','field');assert p.evaluate('window.jianzBack()');checkpage('discover');assert p.locator('.projectrow').count()==1 and '地球科学学院' in p.locator('.results-line').inner_text()
        p.locator('[name=q]').fill('XYZ无结果');submit('search');assert p.locator('.empty').is_visible();act('reset');assert p.locator('.projectrow').count()==6
        act('ask');act('suggest','做一张招新海报');assert p.locator('.projectrow').first.get_attribute('data-id')=='poster';act('back');act('open','voice');act('experience','voice');assert '.apk' in p.locator('.demoout').inner_text();act('back');act('back')
        p.set_viewport_size({'width':360,'height':500});p.locator('main').evaluate('el=>el.scrollTop=el.scrollHeight');last=p.locator('.projectrow').last;last.scroll_into_view_if_needed();pos=p.locator('main').evaluate('el=>el.scrollTop');assert pos>0;last.click();checkpage('detail');p.evaluate('history.back()');p.wait_for_function("document.querySelector('#jz-pocket-062').dataset.page==='discover'");assert abs(p.locator('main').evaluate('el=>el.scrollTop')-pos)<3
        tab(2);act('forum-mode','比赛组队');act('forum-thread','p2');act('dm','lin');assert '交换样例' in p.locator('.bubble.mine').inner_text();tab(3);act('profile');p.locator('[name=name]').fill('小岚');submit('profile');assert '小岚' in p.locator('.profilecard').inner_text();act('certs');act('cert','company');p.locator('[name=org]').fill('示例机构');p.locator('[name=unit]').fill('项目组');submit('cert');assert '待审核' in p.locator('main').inner_text();tab(3);act('inbox');act('dm','lab');assert '企业认证' in p.locator('.bar').inner_text()
        tab(3);act('publish');p.locator('[name=title]').fill('田野索引');p.locator('[name=short]').fill('整理课堂样例');p.locator('[name=desc]').fill('用于调试');p.locator('[name=url]').fill('https://example.invalid/field');submit('publish');assert '田野索引' in p.locator('.detailtitle').inner_text()
        act('edit-work');assert p.locator('[name=title]').input_value()=='田野索引';p.locator('[name=title]').fill('田野索引 2');submit('edit-work');assert '田野索引 2' in p.locator('.detailtitle').inner_text()
        act('save-work');assert p.locator('[data-act=save-work]').get_attribute('aria-pressed')=='true'
        p.reload();checkpage('home');tab(3);assert '田野索引 2' in p.locator('.profile-items').inner_text();act('desk-mode','saved');assert '田野索引 2' in p.locator('.profile-items').inner_text();act('desk-mode','recent');assert '石迹手记' in p.locator('.profile-items').inner_text()
        tab(0);act('home-mode','new');assert '田野索引 2' in p.locator('.exhibit').inner_text()
        for w in (320,375,390,402,768,1200):
            p.set_viewport_size({'width':w,'height':800});p.goto(url);checkwidth()
            for j in (0,1,2,3):
                tab(j);checkwidth();nav=p.locator('.dockbtn' if w<1000 else '.side-item').first;rect=nav.bounding_box();assert rect['width']>=48 and rect['height']>=48 and rect['y']+rect['height']<=801
        p.evaluate("localStorage.removeItem('jianz.workspace.v1')")
        p.set_viewport_size({'width':1440,'height':900});p.goto(url);checkpage('home');checkwidth()
        p.mouse.move(0,0)
        assert p.locator('#jz-shelf').is_visible() and p.locator('#jz-side-nav').is_visible() and not p.locator('.dock').is_visible();png('desktop-home')
        tab(1);checkpage('discover');png('desktop-discover');act('open','field');checkpage('detail');png('desktop-detail')
        p.goto(PAGE.as_uri());checkpage('home');assert p.evaluate('window.jianzBack()') is False
        p.emulate_media(reduced_motion='reduce',color_scheme='dark');tab(1);assert p.locator('.gel').evaluate('el=>el.getAnimations().length')==0;assert p.locator('.marker').evaluate('el=>getComputedStyle(el).transitionDuration')=='0s';checkwidth();p.set_viewport_size({'width':390,'height':844});png('dark-discover');p.emulate_media(reduced_motion='no-preference',color_scheme='light');tab(0);track=p.locator('.track').bounding_box();y=track['y']+track['height']/2;p.mouse.move(track['x']+track['width']/8,y);p.mouse.down();p.mouse.move(track['x']+5*track['width']/8,y,steps=9);p.mouse.up();checkpage('forum');assert not errors,errors;assert not external,external
        ctx.close();browser.close()
    pages=['home','discover','detail'];montage=Image.new('RGB',(3*390+64,844+32),'#e6ebe6')
    for i,name in enumerate(pages):
        with Image.open(IMAGES/(name+'.png')) as screenshot:montage.paste(screenshot.convert('RGB'),(16+i*(390+16),16))
    montage.save(IMAGES/'界面预览.jpg',quality=91,optimize=True)

if __name__=='__main__':
    with TemporaryDirectory() as d:
        (Path(d)/PAGE.name).write_bytes(PAGE.read_bytes())
        with ThreadingHTTPServer(('127.0.0.1',0),partial(LocalHandler,directory=d)) as http:
            thread=Thread(target=http.serve_forever,daemon=True);thread.start()
            try:run('http://127.0.0.1:'+str(http.server_port)+'/'+quote(PAGE.name))
            finally:http.shutdown();thread.join()
    print('PASS: homepage, images, filters, draft/cancel, sort, Android and browser back, scroll restoration, examples, review, messages, forum, local profile/verification/publication, drag, dark mode, reduced motion, viewport widths and no external requests.')
