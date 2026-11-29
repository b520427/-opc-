"""Verify distinct visible mascot art per task, its decoded bytes and mobile bounds."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
from PIL import Image,ImageDraw


UI=Path(__file__).resolve().parents[1]
DEFAULT=UI/'previews/planet-polish-r5/mascot'


def verify(url, out):
    out.mkdir(parents=True,exist_ok=True)
    report={'input':hashlib.sha256(urlopen(url, timeout=6).read()).hexdigest(),'checks':[]}
    def digest(raw):return hashlib.sha256(raw).hexdigest()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        for w,h in ((320,568),(390,844),(438,533)):
            page=browser.new_page(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,reduced_motion='reduce')
            page.goto(url)
            page.wait_for_function("!document.querySelector('.app').inert")
            page.evaluate('document.fonts.ready')
            def act(a,i=None):
                sel=f'button[data-act="{a}"]'+(f'[data-id="{i}"]' if i is not None else '')
                page.locator(sel+':visible').first.click()
            def shot(name):
                page.screenshot(path=str(out/f'{name}-{w}.png'))
            def art(name,selector,file,avoid):
                img=page.locator(selector)
                img.wait_for(state='visible')
                img.evaluate('el=>el.decode()')
                uri=img.get_attribute('src')
                got=digest(base64.b64decode(uri.split(',',1)[1]))
                assert got==digest(file.read_bytes()),(name,got)
                geometry=img.evaluate("""(img,sel)=>{
                    const rect=img.getBoundingClientRect(),bounds=[rect.x,rect.y,rect.width,rect.height], issues=[];
                    const main=document.querySelector('main').getBoundingClientRect();
                    if(rect.left<main.left-1||rect.right>main.right+1)issues.push('overflow');
                    for(const el of document.querySelectorAll(sel)){
                      const r=el.getBoundingClientRect();
                      if(r.width && r.height && Math.min(r.right,rect.right)-Math.max(r.left,rect.left)>1 &&
                         Math.min(r.bottom,rect.bottom)-Math.max(r.top,rect.top)>1)issues.push(el.className);
                    }
                    return {bounds,issues}
                }""",avoid)
                assert not geometry['issues'],(name,w,geometry)
                report['checks'].append({'view':name,'width':w,'sha256':got,'bounds':geometry['bounds']})
                if w==438:shot(name)
            act('tab','1')
            art('plaza','.dir-mascot img',UI/'assets/planet/poses/guide.webp','.dir-head .dir-brand,.dir-head button')
            act('tab','2')
            art('forum','.com-forum-dragon img',UI/'assets/planet/poses/wave.webp','.com-brand,.section-mast button')
            act('forum-tab','messages')
            assert page.locator('.com-forum .com-mascot').count()==0
            act('forum-tab','activity')
            art('activity','.com-activity-art img',UI/'assets/planet/poses/listen.webp','.activity-empty h2,.activity-empty p,.activity-empty button')
            act('tab','3')
            art('mine','.com-profile-dragon img',UI/'assets/planet/generated/folder.webp','.com-identity,.com-profile>.avatar')
            assert page.locator('.com-mine .com-mascot').count()==1
            page.close()
        browser.close()
    report['status']='passed'
    (out/'contexts.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    poster=Image.new('RGB',(4*261+3*5,318),'#e4ebf5')
    for i,k in enumerate(('plaza','forum','activity','mine')):
        with Image.open(out/f'{k}-438.png') as im:
            im.thumbnail((261,318),Image.Resampling.LANCZOS);poster.paste(im,(i*266,0))
    poster.save(out/'mobile-438.webp',quality=90)
    print(report['status'],len(report['checks']),'art placements;',report['input'])


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--url',default='http://127.0.0.1:8791/')
    ap.add_argument('--out',type=Path,default=DEFAULT);args=ap.parse_args();verify(args.url,args.out)
