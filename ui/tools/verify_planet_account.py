"""Walk account, certification and mentor screens in a clean Chrome profile."""
import json
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from verify_planet import wait_for_settled_frame

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'ui/previews/planet-release'
SCREENS=OUT/'screens'


def run():
    SCREENS.mkdir(parents=True,exist_ok=True)
    data={'checks':[],'views':{},'errors':[]}
    with sync_playwright() as pw:
        br=pw.chromium.launch(channel='chrome',args=['--no-proxy-server'])
        p=br.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
        p.set_default_timeout(5000)
        p.on('pageerror',lambda x:data['errors'].append(str(x)))
        p.goto((ROOT/'灵感星球-首页预览.html').as_uri())

        def act(name,id=None):
            sel=f'button[data-act="{name}"]'+(f'[data-id="{id}"]' if id is not None else '')
            p.locator(sel+':visible').first.click()
        def form(which,name,val):p.locator(f'form[data-form="{which}"] [name="{name}"]').fill(val)
        def submit(which):p.locator(f'form[data-form="{which}"] button[type=submit]').click()
        def route(name):expect(p.locator('#jz-pocket-062')).to_have_attribute('data-page',name)
        def snap(name):
            dims=[]
            for w,h in [(320,568),(430,932),(390,844)]:
                p.set_viewport_size({'width':w,'height':h})
                m=p.locator('main').evaluate('m=>[m.clientWidth,m.scrollWidth,document.documentElement.scrollWidth]')
                assert m[1]<=m[0]+1 and m[2]<=w+1,(name,w,m)
                dims.append([w,*m])
            p.locator('main').evaluate('m=>m.scrollTop=0')
            expect(p.locator('#jz-toast')).to_be_hidden()
            wait_for_settled_frame(p)
            p.screenshot(path=SCREENS/(name+'.png'),animations='disabled')
            data['views'][name]=dims

        snap('home')
        act('tab','1');route('discover');snap('discover')
        pieces=p.locator('.plaza-grid .piece')
        modal=p.locator('#jz-filters')
        def choose(group,label):
            choice=modal.locator(f'[data-choice="{group}"]')
            head=choice.locator('.choice-head')
            if head.get_attribute('aria-expanded')!='true':
                head.click()
            option=choice.get_by_role('radio',name=label,exact=True)
            option.click()
            expect(option).to_have_attribute('aria-checked','true')
        expect(pieces).to_have_count(9)
        act('filters');expect(modal).to_be_visible()
        choose('college','地球科学学院')
        act('cancel-filters');expect(modal).to_be_hidden()
        expect(pieces).to_have_count(9)
        expect(p.locator('.dir-summary')).to_be_hidden()
        act('filters')
        choose('college','地球科学学院')
        choose('type','工作流')
        expect(modal.locator('#jz-apply')).to_have_text('查看 0 件作品')
        submit('filters');expect(modal).to_be_hidden();route('discover')
        expect(p.locator('.dir-summary')).to_contain_text('地球科学学院 / 工作流')
        expect(p.locator('.results-line')).to_contain_text('0 件作品')
        expect(pieces).to_have_count(0)
        empty=p.locator('.dir-empty')
        expect(empty.get_by_role('heading')).to_have_text('没有匹配的作品')
        snap('discover-empty')
        empty.locator('button[data-act="reset"]').click()
        expect(empty).to_be_hidden()
        expect(pieces).to_have_count(9)
        expect(p.locator('.results-line')).to_contain_text('9 件作品')
        expect(p.locator('.dir-summary')).to_be_hidden()
        expect(p.get_by_role('button',name='全部',exact=True)).to_have_attribute('aria-pressed','true')
        data['checks'].append('广场筛选：取消保留 9 件，地球科学学院与工作流组合得到 0 件，空态清除后恢复全部 9 件')
        act('tab','0')
        act('inbox');route('inbox');snap('inbox')
        act('dm','teacher');route('chat');snap('chat')
        for n in range(20):
            form('message','text',f'第 {n+1} 条 · 下周三下午我们可以一起看第二版的复测记录。');submit('message')
        assert p.locator('.ac-talk-scroll').evaluate('e=>e.scrollHeight>e.clientHeight && Math.abs(e.scrollHeight-e.clientHeight-e.scrollTop)<3')
        assert p.locator('.ac-turn.out').count()==20
        p.set_viewport_size({'width':320,'height':425})
        p.locator('[name=text]').focus()
        assert p.locator('.ac-compose').bounding_box()['y']+p.locator('.ac-compose').bounding_box()['height']<=426
        p.set_viewport_size({'width':390,'height':844})
        act('back');expect(p.locator('[data-act=dm][data-id=teacher]')).to_contain_text('第 20 条')
        assert p.locator('[data-act=dm][data-id=teacher] .dot').count()==0
        data['checks'].append('同一会话 20 次发送、消息预览、未读清除、长会话停在末条、矮视口输入区可达')
        act('tab','3');act('profile');snap('profile')
        form('profile','name','青屿');form('profile','bio','在地学实习里做小工具。');submit('profile');route('mine')
        p.reload();act('tab','3');expect(p.locator('main')).to_contain_text('青屿')
        act('certs');snap('certs')
        for name,screen in [('school','cert-school'),('company','cert-company'),('student','cert')]:
            act('cert',name);snap(screen)
            form('cert','org','测试机构');form('cert','unit','测试部门');submit('cert')
            expect(p.locator('.ac-state')).to_contain_text('待审核')
            if name=='student':snap('cert-pending')
            act('back')
        act('back');act('mentors');snap('mentors-empty');act('back')
        data['checks'].append('资料刷新后保留；三种身份各自提交并显示待审核；空候选夹')
        act('settings');snap('settings');act('preferences');snap('preferences')
        sw=p.get_by_role('switch',name='私信问询');sw.click();expect(sw).to_have_attribute('aria-checked','false')
        act('back');act('preferences');expect(sw).to_have_attribute('aria-checked','false');act('back')
        act('opinion');snap('opinion');form('opinion','text','希望更多院系参与互测。');submit('opinion')
        expect(p.locator('.opinion-row')).to_contain_text('希望更多院系参与互测。');act('back')
        act('password');snap('password')
        form('password','next','sample-pass-1');form('password','repeat','sample-pass-2');submit('password')
        expect(p.get_by_role('alert').first).to_contain_text('不一致')
        show=p.locator('[data-visibility=next]');show.click();expect(p.locator('[name=next]')).to_have_attribute('type','text');show.click()
        form('password','repeat','sample-pass-1');submit('password');route('settings')
        act('password');snap('password-change')
        for name,value in [('current','sample-pass-1'),('next','sample-pass-2'),('repeat','sample-pass-2')]:form('password',name,value)
        submit('password');route('settings')
        act('session');snap('session');act('confirm-logout');route('login');snap('login')
        p.reload();route('login')
        form('login','current','sample-pass-1');submit('login');expect(p.get_by_role('alert').first).to_contain_text('不正确')
        form('login','current','sample-pass-2');submit('login');route('home')
        data['checks'].append('通知、反馈回执、密码显隐/错误/修改、退出跨刷新、旧密码拒绝和新密码进入')
        act('tab','1');act('open','field');act('candidate','field');snap('guidance')
        form('guidance','note','下次复测保留原始对照。');form('guidance','due','2026-12-06');submit('guidance')
        act('tab','3');act('mentors');snap('mentors')
        expect(p.locator('.candidate-card')).to_contain_text('下次复测保留原始对照。')
        card=p.locator('.candidate-card [data-act=project-card]')
        if card.count():
            card.click();snap('project-card')
        else:
            from compose_path import choose_work
            act('tab','0');choose_work(p)
            for name,value in [('title','实习记录样例'),('short','整理观察记录'),('desc','这是项目卡导出验收样例。'),('sample','地点和岩性'),('expected','一份记录表')]:form('publish',name,value)
            p.locator('[name=consent]').check();submit('publish');route('detail')
            act('candidate');form('guidance','note','带原文复核');submit('guidance')
            act('tab','3');act('tab','3');act('mentors');act('project-card');snap('project-card')
        assert not data['errors'],data['errors']
        data['checks'].append('候选作品、指导意见、复测日期与已授权项目卡')
        data.update(status='passed',checked_at=datetime.now(timezone.utc).isoformat())
        (OUT/'account.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf-8')
        print(len(data['views']),'states;',len(data['checks']),'scenario families; no JS errors')
        br.close()


if __name__=='__main__':run()
