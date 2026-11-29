"""Check the homepage art, labels and copy against actual Chrome layout."""
import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from verify_planet import wait_for_settled_frame

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / '灵感星球-首页预览.html'
OUT = ROOT / 'ui/previews/planet-spacing'
SIZES = ((320, 568), (390, 844), (430, 932))

METRICS = r"""route => {
  const issues=[], observations={}, buttons=[];
  const box=e => e.getBoundingClientRect();
  const all=(scope,sel)=>[...scope.querySelectorAll(sel)];
  const one=(scope,sel)=>scope.querySelector(sel);
  function rects(e,ink){
    if(!ink)return [box(e)];
    const nodes=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
    let n; const rects=[];
    while(n=nodes.nextNode()){
      if(!n.textContent.trim())continue;
      const r=document.createRange();r.selectNodeContents(n);rects.push(...r.getClientRects());
    }return rects;
  }
  function overlap(name,a,b,ink=false){
    const cells=rects(a,ink).flatMap(x=>rects(b,false).map(y=>{
      const w=Math.min(x.right,y.right)-Math.max(x.left,y.left);
      const h=Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top);
      return w>.7&&h>.7 ? Math.round(w*h) : 0;
    }));
    const area=cells.reduce((a,b)=>a+b,0);observations[name]=area;
    if(area)issues.push(`${name}: ${area}px²`);
  }
  function outside(name,e){
    const b=box(e), rows=rects(e,true);const lines=new Set(rows.map(r=>r.y.toFixed(1))).size;
    const clipped=rows.filter(r=>r.right>b.right+1||r.left<b.left-1||r.bottom>b.bottom+1||r.top<b.top-1).length;
    observations[name]={lines,clipped};if(clipped)issues.push(`${name}: ${clipped} clipped fragments`);
  }
  function touch(name,e){
    const b=box(e),entry=[name,Math.round(b.width*10)/10,Math.round(b.height*10)/10];
    buttons.push(entry);if(b.width<43.5||b.height<43.5)issues.push(`touch ${entry.join(':')}`);
  }
  const q=s=>one(document,s);
  const main=q('main');
  if(main.scrollWidth>main.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)issues.push('horizontal overflow');
  if(route==='home'){
    const cover=q('.planet-feature-cover'),art=q('.planet-feature-cover>.planet-art');
    for(const badge of all(document,'.planet-feature .planet-badge')){
      overlap(`featured ${badge.textContent}/art`,badge,art);
      overlap(`featured ${badge.textContent}/intro`,badge,q('.planet-feature-copy>p'));
      overlap(`featured heading/${badge.textContent}`,q('.planet-work-title h2'),badge,true);
    }
    outside('featured heading',q('.planet-work-title h2'));outside('featured intro',q('.planet-feature-copy>p'));
    overlap('featured author/avatar',q('.planet-author>span:last-child'),q('.planet-author .planet-avatar'),true);
    overlap('featured stats/trial',q('.planet-feature-bottom .planet-stats'),q('.planet-feature-bottom .planet-cta'));
    touch('featured cover',cover);touch('featured name',q('.planet-work-title button'));touch('featured trial',q('.planet-feature-bottom .planet-cta'));
    for(const card of all(document,'.planet-small-card')){
      const id=card.dataset.id, badge=one(card,'.planet-badge'), art=one(card,'.planet-small-art .planet-art'), title=one(card,'strong'), intro=one(card,'.planet-small-summary'), stats=one(card,'.planet-stats');
      touch(id,card);overlap(`${id} badge/art`,badge,art);
      for(const [key,e] of [['heading',title],['intro',intro],['stats',stats]]){
        overlap(`${id} ${key}/badge`,e,badge,true);overlap(`${id} ${key}/art`,e,art,true);
      }
      outside(`${id} intro`,intro);outside(`${id} heading`,title);
    }
    const dis=q('.planet-discussion'),mascot=one(dis,'.planet-discussion-art'),btn=one(dis,'button');
    const people=one(dis,'.planet-discussion-people>span:last-child');
    for(const [key,e] of [['heading',one(dis,'h2')],['people',people],['topic',one(dis,':scope>p')]]){
      overlap(`discussion ${key}/art`,e,mascot,true);overlap(`discussion ${key}/button`,e,btn,true);
    }
    outside('discussion topic',one(dis,':scope>p'));
    overlap('discussion people/avatars',people,one(dis,'.planet-avatar-stack'),true);
    overlap('discussion action/art',btn,mascot);touch('discussion',btn);
    const hero=q('.planet-hero-art');
    outside('hero tagline',q('.planet-hero-copy>p'));
    if(observations['hero tagline'].lines>1)issues.push('hero tagline wraps');
    for(const [key,e] of [['heading',q('.planet-hero h2')],['subheading',q('.planet-hero-copy>p')],['action',q('.planet-hero-copy button')]]){
      overlap(`hero ${key}/art`,e,hero,key!=='action');
    }
  }else{
    const head=q('.dir-head'),mascot=one(head,'.dir-mascot');
    overlap('directory brand/art',one(head,'.dir-brand'),mascot,true);
    overlap('directory bell/art',one(head,'button'),mascot);
    for(const card of all(document,'.dir-card')){
      const id=card.dataset.id, cover=one(card,'.dir-cover'), author=one(card,'.dir-author'),stat=one(card,'.dir-stat');
      overlap(`${id} cover/title`,one(card,'.piece-title'),cover,true);
      overlap(`${id} author/stat`,author,stat,true);outside(`${id} directory title`,one(card,'.piece-title'));
      outside(`${id} directory author`,author);touch(`directory ${id}`,card);
    }
  }
  return {issues,observations,buttons};
}"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--html', type=Path, default=DEFAULT)
    ap.add_argument('--stage', choices=['before', 'after'], default='after')
    args = ap.parse_args()
    html = args.html.resolve()
    folder = OUT / args.stage
    folder.mkdir(parents=True, exist_ok=True)
    result = {'html_sha256': hashlib.sha256(html.read_bytes()).hexdigest(), 'sizes': {}, 'errors': []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', args=['--no-proxy-server'])
        for w, h in SIZES:
            page = browser.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1, reduced_motion='reduce')
            page.on('pageerror', lambda e: result['errors'].append(str(e)))
            page.goto(html.as_uri())
            def capture(label):
                wait_for_settled_frame(page)
                page.evaluate("() => Promise.all([...document.images].filter(i => i.complete).map(i=>i.decode().catch(()=>{})))")
                page.screenshot(path=folder / f'{w}-{label}.png', animations='disabled')
            capture('home')
            page.locator('.planet-feature').evaluate("el=>el.scrollIntoView({block:'start'})")
            capture('works')
            home = page.evaluate(METRICS, 'home')
            page.locator('.planet-discussion').evaluate("el=>el.scrollIntoView({block:'center'})")
            capture('discussion')
            for card in page.locator('.planet-small-card').all():
                title = card.locator('strong').inner_text()
                card.click()
                expect(page.locator('.detailtitle h2')).to_have_text(title)
                page.locator('main [data-act="back"]').first.click()
            page.locator('.planet-feature-cover').click()
            expect(page.locator('.detailtitle h2')).to_have_text('校园智能助手')
            page.locator('main [data-act="back"]').first.click()
            page.locator('.planet-feature-bottom [data-act="experience"]').click()
            expect(page.locator('#jz-pocket-062')).to_have_attribute('data-page','experience')
            page.locator('main [data-act="back"]').first.click()
            page.locator('.planet-discussion > button').click()
            expect(page.locator('#jz-pocket-062')).to_have_attribute('data-page','forum')
            page.locator('.dock [data-act="tab"][data-id="1"]').click()
            capture('directory')
            directory = page.evaluate(METRICS, 'directory')
            page.locator('.dir-head [data-act="inbox"]').click()
            expect(page.locator('#jz-pocket-062')).to_have_attribute('data-page','inbox')
            result['sizes'][str(w)] = {'home': home, 'directory': directory}
            print(w, 'home:',home['issues'], 'directory:', directory['issues'], flush=True)
            page.close()
        browser.close()
    (folder / 'geometry.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf-8')
    if args.stage == 'after':
        assert not result['errors'] and not any(route['issues'] for size in result['sizes'].values() for route in size.values()), result['errors']


if __name__ == '__main__':
    main()
