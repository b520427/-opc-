"""Sample actual painted clip geometry across an interrupted selection in Chrome."""
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[2]
HTML=ROOT/'灵感星球-首页预览.html'
OUT=ROOT/'ui/previews/planet-interaction'


def verify():
    OUT.mkdir(exist_ok=True)
    record={'html_sha256':hashlib.sha256(HTML.read_bytes()).hexdigest()}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        errors=[]
        page.on('pageerror',lambda exc: errors.append(str(exc)))
        page.goto(HTML.as_uri())
        page.wait_for_function("!document.querySelector('.app').inert && document.fonts.status==='loaded'")
        sample=page.evaluate("""async()=>{
          const target=id=>document.querySelector(`button[data-act=home-mode][data-id="${id}"]`);
          const ink=()=>document.querySelector('.planet-selection-ink');
          const frame=()=>new Promise(requestAnimationFrame);
          function left(){
            const node=ink(), clip=getComputedStyle(node).clipPath.split(' round')[0].slice(6);
            const sides=clip.match(/calc\\([^)]*\\)|[-.\\d]+(?:px|%)/g);
            const probe=document.createElement('i');
            probe.style.cssText='position:absolute;left:'+(sides[3]||sides[1]||sides[0]);
            node.parentNode.appendChild(probe);const x=parseFloat(getComputedStyle(probe).left);probe.remove();return x;
          }
          const hero=document.querySelector('.planet-hero'),btn=target('hot');
          const from=left(); target('rank').click();
          const flight=ink().getAnimations()[0];
          // Seek on the *real* rendering timeline so a busy first frame cannot
          // turn the interrupt test into a test of an already finished slide.
          flight.pause();await flight.ready;flight.currentTime=72;await frame();
          const mid=left();
          const selected=document.querySelector('.planet-tab.selected').offsetLeft;
          target('new').click();const restarted=left();
          const content=document.querySelector('.planet-alt-feed h2').textContent;
          await Promise.all(ink().getAnimations().map(a=>a.finished));
          return {from,mid,selected,restarted,settled:left(),target:target('new').offsetLeft,content,
            stable:btn===target('hot')&&hero===document.querySelector('.planet-hero')};
        }""")
        assert 0<=sample['from']<1 and 4<sample['mid']<sample['selected']-3,sample
        assert abs(sample['mid']-sample['restarted'])<2 and abs(sample['settled']-sample['target'])<1,sample
        assert '最新' in sample['content'] and sample['stable'],sample
        record['interrupted_selection_css_px']=sample
        new=page.locator('button[data-act=home-mode][data-id=new]')
        new.focus()
        page.keyboard.press('ArrowRight')
        expect(page.locator('button[data-id=rank][data-act=home-mode]')).to_be_focused()
        page.emulate_media(reduced_motion='reduce')
        page.keyboard.press('Home')
        expect(page.locator('.planet-tab.selected')).to_be_focused()
        assert page.locator('.planet-selection-ink').evaluate('el=>el.getAnimations().length')==0
        record['keyboard_and_reduced_motion']=True
        # Contact moves away into a native pan. It must not leave a button
        # looking pressed or open the directory on release.
        page.emulate_media(reduced_motion='no-preference')
        cdp=page.context.new_cdp_session(page);cta=page.locator('.planet-cta[data-act=profile-plaza]');pos=cta.bounding_box()
        def touch(kind,dy=0):
            pts=[] if kind in ('touchCancel','touchEnd') else [{'x':pos['x']+22,'y':pos['y']+20+dy,'id':1}]
            cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':pts})
        touch('touchStart')
        expect(cta).to_have_attribute('data-contact','down')
        page.wait_for_function("parseFloat(getComputedStyle(document.querySelector('.planet-cta')).scale)<.995")
        touch('touchMove',-26);touch('touchCancel')
        expect(cta).not_to_have_attribute('data-contact','down')
        expect(page.locator('.planet-app')).to_have_attribute('data-page','home')
        record['trusted_press_pan_cancel']=True
        page.locator('.dockbtn[data-id="1"]').tap()
        expect(page.locator('main')).to_have_attribute('data-enter','switch')
        first=page.locator('main button[data-act=open]').first
        first.tap()
        expect(page.locator('main')).to_have_attribute('data-enter','push')
        page.locator('main button[data-act=back]').first.tap()
        expect(page.locator('main')).to_have_attribute('data-enter','pop')
        record['tab_detail_back']=['switch','push','pop']
        assert not errors,errors
        browser.close()
    record['status']='passed'
    path=OUT/'verification.json'
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(record,ensure_ascii=False,indent=2),'utf8');tmp.replace(path)
    print('PASS: interrupted selection, focus, reduced motion, real touch cancellation and navigation.')


if __name__=='__main__':
    verify()
