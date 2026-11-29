"""Exercise section switching, the empty-state exit and form obstruction in the shipped UI."""
import hashlib
import json
import argparse
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'ui/previews/planet-polish-r5/after'


def run(browser, w, h, setting):
    page = browser.new_page(viewport={'width':w, 'height':h}, reduced_motion=setting, has_touch=True)
    page.set_default_timeout(5000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    sha=hashlib.sha256(page.goto('http://127.0.0.1:8791/').body()).hexdigest()
    page.wait_for_function("document.querySelector('.planet-home') && !document.querySelector('.app').inert")
    main=page.locator('main')
    def btn(act,id=None):
        return page.locator(f'button[data-act="{act}"]'+(f'[data-id="{id}"]' if id is not None else '')+':visible').first
    def current(rail):
        return main.locator(rail+' [aria-pressed=true]')
    page.keyboard.press('Control+k')
    search=page.get_by_role('searchbox',name='搜索作品')
    shell=page.get_by_role('search',name='作品搜索')
    page.evaluate("""async ()=>{await new Promise(requestAnimationFrame);const main=document.querySelector('main');
       await Promise.all([...main.getAnimations(),...main.firstElementChild.getAnimations()].map(a=>a.finished.catch(()=>{})));}""")
    priorShell=shell.bounding_box()
    search.fill('zzzzzzz-nomatch')
    prior=search.bounding_box()
    search.press('Enter')
    expect(main.locator('.pr-empty-art img')).to_be_visible()
    expect(main.locator('.pr-query-head .pr-mascot')).to_be_hidden()
    new=search.bounding_box()
    assert all(abs(new[k]-prior[k])<=1 for k in ['x','y','width','height']),(prior,new)
    finalShell=shell.bounding_box()
    assert all(abs(finalShell[k]-priorShell[k])<=1 for k in ['x','y','width','height']),(priorShell,finalShell)
    btn('tab','2').click()
    btn('forum-tab','community').focus()
    page.keyboard.press('End')
    expect(current('.forum-tabs')).to_have_attribute('data-id','activity')
    expect(current('.forum-tabs')).to_be_focused()
    btn('forum-open-community').click()
    expect(current('.forum-tabs')).to_have_attribute('data-id','community')
    expect(current('.forum-tabs')).to_be_focused()
    motion=page.evaluate("""() => {
      const b=id=>document.querySelector(`.forum-tabs [data-id="${id}"]`), ink=()=>document.querySelector('.section-rail-ink');
      b('activity').click();
      const a=ink().getAnimations()[0]; if(!a)return {static:true};
      a.pause();a.currentTime=75;const before=ink().getBoundingClientRect().left;
      b('messages').click();const next=ink().getAnimations()[0]; next.pause();next.currentTime=0;
      const after=ink().getBoundingClientRect().left;next.finish();
      return {static:false,reversalGap:Math.abs(before-after)};
    }""")
    assert motion['static']==(setting=='reduce'), motion
    assert motion.get('reversalGap',0)<1,motion
    btn('tab','3').click()
    btn('desk-mode','works').focus()
    page.keyboard.press('ArrowRight')
    expect(current('.desk-tabs')).to_have_attribute('data-id','liked')
    expect(current('.desk-tabs')).to_be_focused()
    page.keyboard.press('Home')
    expect(current('.desk-tabs')).to_have_attribute('data-id','works')
    btn('profile').click()
    main.locator('[name=name]').fill('X'*16)
    main.locator('[name=bio]').fill('W'*120)
    main.get_by_role('button',name='保存资料').click()
    identity=main.locator('.com-identity')
    expect(identity.locator('h2')).to_contain_text('X'*16)
    long=identity.evaluate("""async e=>{ const m=e.closest('main'),img=e.parentElement.querySelector('.com-profile-dragon img');
      await img.decode(); const r=img.getBoundingClientRect(),nw=img.naturalWidth,nh=img.naturalHeight;
      const k=Math.min(r.width/nw,r.height/nh),x0=r.left+(r.width-k*nw)/2,y0=r.bottom-k*nh;
      const c=document.createElement('canvas'); c.width=nw;c.height=nh; const ctx=c.getContext('2d');ctx.drawImage(img,0,0);
      const px=ctx.getImageData(0,0,nw,nh).data; let pairs=0;
      const walk=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
      for(let t=walk.nextNode();t;t=walk.nextNode()){const range=document.createRange();range.selectNodeContents(t);
        for(const rect of range.getClientRects()){
          const begX=Math.max(0,Math.ceil((rect.left-x0)/k)),endX=Math.min(nw,Math.ceil((rect.right-x0)/k));
          const begY=Math.max(0,Math.ceil((rect.top-y0)/k)),endY=Math.min(nh,Math.ceil((rect.bottom-y0)/k));
          for(let y=begY;y<endY;y++) for(let x=begX;x<endX;x++) if(px[(y*nw+x)*4+3]>127)pairs++;
        }}
      return {pageOverflow:m.scrollWidth-m.clientWidth,textOverflow:e.scrollWidth-e.clientWidth,opaqueArtInsideTextRects:pairs};}""")
    assert max(long['pageOverflow'],long['textOverflow'])<=1 and not long['opaqueArtInsideTextRects'],long
    page.screenshot(path=OUT/f'profile-long-{w}.png')
    btn('compose-menu').click()
    page.locator('[data-compose-route=publish]').click()
    form=main.locator('.work-form')
    submit=form.locator(':scope > .primary')
    assert submit.evaluate("e=>getComputedStyle(e).position")=='static'
    submit.scroll_into_view_if_needed()
    hit=submit.evaluate("""e=>{const b=e.getBoundingClientRect();return e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))}""")
    assert hit
    if w==438:page.screenshot(path=OUT/'publish-last-438.png')
    assert not errors,errors
    page.close()
    return {'viewport':[w,h],'motionPreference':setting,'html_sha256':sha,'sectionTransition':motion,
            'communityShortcutAndFocus':True,'shelfKeyboard':True,'singleSearchEmptyMascotFixedInput':True,
            'maxLengthProfile':long,'finalSubmitReceivesHit':hit}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=OUT);OUT=parser.parse_args().out
    OUT.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as p:
        b=p.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        states=[run(b,w,h,m) for w,h,m in [(320,568,'reduce'),(438,533,'no-preference'),(390,844,'reduce')]]
        b.close()
    sha=hashlib.sha256((ROOT/'灵感星球-首页预览.html').read_bytes()).hexdigest()
    assert all(r['html_sha256']==sha for r in states)
    (OUT/'surfaces.json').write_text(json.dumps({'html_sha256':sha,'runs':states},ensure_ascii=False,indent=2),'utf8')
    print('Verified 3 viewport/preference pairs; empty-state exit, focus, rapid reversal, max-length profile, submit hit.')
