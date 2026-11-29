"""Inspect actual painted control bounds at mobile widths. Keep intentional scroll rails separate."""
import argparse
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'ui/previews/planet-polish-r5'
JS=r'''() => {
 const main=document.querySelector('main'), d=document.querySelector('dialog[open]'), scope=d||main;
 const root=scope.getBoundingClientRect();
 const issues=[],rails=new Set(), clips=new Set();
 const fmt=e=>(e.dataset.act||e.classList[0]||e.tagName)+':'+(e.textContent||e.ariaLabel||'').trim().slice(0,23);
 for(const e of scope.querySelectorAll('button,input:not([type=hidden]),select,textarea,a[href],summary')){
  const r=e.getBoundingClientRect(),s=getComputedStyle(e);
  if(!r.width||!r.height||s.visibility==='hidden'||e.closest('[hidden],.visually,.sr-only') || s.clipPath==='inset(50%)' || (r.width<=1.5&&r.height<=1.5))continue;
  let rail=null;
  for(let a=e.parentElement;a&&a!==scope;a=a.parentElement)
   if(['auto','scroll'].includes(getComputedStyle(a).overflowX)&&a.scrollWidth>a.clientWidth+1){rail=a;break}
  if(rail)rails.add(rail.className);
  if(!rail&&(r.right>root.right+1||r.left<root.left-1))issues.push({reason:'outside page',control:fmt(e),left:r.left,right:r.right});
  if(!e.matches('button,summary,a'))continue;
  const tw=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
  for(let t=tw.nextNode();t;t=tw.nextNode()){
   if(!t.textContent.trim()||t.parentElement.closest('svg,.visually,.sr-only,[aria-hidden=true]'))continue;
   const range=document.createRange();range.selectNodeContents(t);
   for(const tr of range.getClientRects()){
    if(!tr.width||!tr.height||tr.left>=r.left-2&&tr.right<=r.right+2)continue;
    let crop=false;for(let a=t.parentElement;a&&e.contains(a);a=a.parentElement){if(getComputedStyle(a).textOverflow==='ellipsis'||getComputedStyle(a).webkitLineClamp!=='none'&&getComputedStyle(a).webkitLineClamp!==''){crop=true;break}}
    if(crop){clips.add(fmt(e));continue}
    issues.push({reason:'label exceeds control',control:fmt(e),text:t.textContent.slice(0,18),left:tr.left-r.left,right:tr.right-r.right});
   }
  }
 }
 return {issues,rails:[...rails],ellipses:[...clips],scrollWidth:scope.scrollWidth,clientWidth:scope.clientWidth}
}'''

def main():
    arg=argparse.ArgumentParser();arg.add_argument('phase',choices=['before','after']);arg.add_argument('--url',default='http://127.0.0.1:8791/');arg.add_argument('--out',type=Path,default=OUT);c=arg.parse_args()
    folder=c.out/c.phase;folder.mkdir(parents=True,exist_ok=True)
    result={};digest=None
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        for w,h in [(320,568),(438,533),(390,844)]:
            pg=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=True,reduced_motion='reduce')
            pg.set_default_timeout(5000)
            response=pg.goto(c.url);sha=hashlib.sha256(response.body()).hexdigest()
            if digest:assert sha==digest
            digest=sha
            pg.wait_for_function("document.querySelector('.planet-home') && !document.querySelector('.app').inert")
            pg.evaluate('document.fonts.ready')
            def visit(sel):
                pg.locator(sel+':visible').first.click()
            def act(key,id=None):visit(f'[data-act="{key}"]'+(f'[data-id="{id}"]' if id else ''))
            def back():pg.keyboard.press('Escape')
            def shot(name):
                pg.evaluate('()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))')
                info=pg.evaluate(JS);result[f'{w}/{name}']=info
                if w==438 or (w==320 and info['issues']):
                    pg.screenshot(path=folder/f'{name}-{w}.png')
            shot('home')
            if w==438:pg.locator('.dockarea').screenshot(path=folder/'dock-closeup.png')
            act('home-mode','new');shot('home-latest');act('home-mode','rank');shot('home-rank');act('home-mode','hot')
            act('tab','1');shot('discover')
            act('filters');shot('filters');back()
            visit('.dir-card');shot('detail');act('experience');shot('experience');back();back()
            act('global-search');shot('search');back()
            act('tab','2');shot('forum');act('forum-thread');shot('thread');back()
            act('forum-tab','messages');shot('messages');act('forum-tab','activity');shot('activity')
            act('forum-new');shot('newpost');back()
            act('tab','3');shot('mine');act('desk-mode','saved');shot('saved')
            act('profile');shot('profile');back()
            act('settings');shot('settings');back();act('certs');shot('certs');back()
            act('compose-menu');shot('compose');visit('[data-compose-route="publish"]');shot('publish')
            pg.close()
        browser.close()
    data={'build_sha256':digest,'phase':c.phase,'checks':result}
    (folder/'geometry.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    unique=sorted({x['control']+' '+x['reason'] for r in result.values() for x in r['issues']})
    print(f"{len(result)} states; issues:",unique)
    if c.phase=='after' and unique:raise SystemExit(1)

if __name__=='__main__':main()
