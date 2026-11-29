"""Record real gestures on the shipped file and assemble the same-size before/after plates."""
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[2]
HTML=ROOT/'灵感星球-首页预览.html'
PRE=ROOT/'ui/previews'
OUT=PRE/'planet-interaction'


def plate(key,folder,filename):
    before,after=(PRE/folder/state/filename for state in ('before','after'))
    with Image.open(before) as a, Image.open(after) as b:
        assert a.size==b.size
        w,h=390,844
        canvas=Image.new('RGB',(w*2+36,h+48),'#e8edf4')
        canvas.paste(a.resize((w,h)),(12,40));canvas.paste(b.resize((w,h)),(w+24,40))
        draw=ImageDraw.Draw(canvas)
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
        for x,label in [(12,'调整前'),(w+24,'调整后')]:draw.text((x,8),label,font=font,fill='#23364e')
        canvas.save(OUT/(key+'.webp'),'WEBP',lossless=True)


def run():
    OUT.mkdir(exist_ok=True)
    plate('forum-comparison','planet-forum-timeline','forum-390.png')
    plate('home-comparison','planet-spacing','390-home.png')
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        ctx=browser.new_context(viewport={'width':390,'height':844},device_scale_factor=1,has_touch=True,is_mobile=True,
            reduced_motion='no-preference',record_video_dir=tmp,record_video_size={'width':390,'height':844})
        page=ctx.new_page();page.goto(HTML.as_uri())
        page.wait_for_function("!document.querySelector('.app').inert && document.fonts.status==='loaded'")
        video=page.video
        page.locator('.dockbtn[data-id="2"]').tap()
        page.wait_for_timeout(380)
        cdp=ctx.new_cdp_session(page);app=page.locator('.planet-app')
        def pan(delta,steps):
            def evt(name,y=500):
                pts=[] if name=='touchEnd' else [dict(x=8,y=y,id=1)]
                cdp.send('Input.dispatchTouchEvent',dict(type=name,touchPoints=pts))
            evt('touchStart')
            for step in range(1,steps+1):
                evt('touchMove',500+delta*step/steps);page.wait_for_timeout(25)
            page.wait_for_timeout(85);evt('touchEnd')
        pan(-100,8);expect(app).to_have_attribute('data-feed-dock','hidden')
        page.wait_for_timeout(480)
        pan(26,4);expect(app).not_to_have_attribute('data-feed-dock','hidden')
        page.wait_for_timeout(430)
        page.locator('.dockbtn[data-id="0"]').tap();page.wait_for_timeout(320)
        for item in ['new','rank','hot']:
            page.locator(f'button[data-act=home-mode][data-id={item}]').tap();page.wait_for_timeout(300)
        page.wait_for_timeout(250);ctx.close();browser.close()
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(video.path()),'-an','-vf','fps=20',
                        '-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',
                        str(OUT/'interaction.mp4')],check=True)
    files=['interaction.mp4','home-comparison.webp','forum-comparison.webp']
    (OUT/'capture.json').write_text(json.dumps(dict(html_sha256=hashlib.sha256(HTML.read_bytes()).hexdigest(),
        files={k:hashlib.sha256((OUT/k).read_bytes()).hexdigest() for k in files}),indent=2),'utf8')
    print('Captured',', '.join(files))


if __name__=='__main__':run()
