"""Exercise the mobile filters and named form controls in a real Chrome page."""
import argparse
import hashlib
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def verify(source, output):
    output.mkdir(parents=True, exist_ok=True)
    report = {"status":"passed", "htmlSHA256":hashlib.sha256(source.read_bytes()).hexdigest(),
              "screens":{}, "viewports":[], "checks":[]}
    with sync_playwright() as engine:
        browser = engine.chromium.launch(channel="chrome", args=["--no-proxy-server"])
        page = browser.new_page(viewport={"width":390,"height":844}, is_mobile=True,
                                has_touch=True, reduced_motion="reduce")
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e:errors.append(str(e)))
        page.goto(source.resolve().as_uri())
        main = page.locator("main")
        page.evaluate("document.fonts.ready")

        def capture(name):
            shot = page.screenshot(path=output/(name+".png"), animations="disabled")
            report["screens"][name] = hashlib.sha256(shot).hexdigest()

        def choose(group, value):
            head = group.locator(".choice-head")
            if head.get_attribute("aria-expanded") != "true":
                head.click()
            group.get_by_role("radio", name=value, exact=True).click()

        for w,h in [(320,568),(390,844),(438,533)]:
            page.set_viewport_size({"width":w,"height":h})
            main.locator("[data-act=filters]").click()
            panel = page.locator("#jz-filters")
            expect(panel).to_be_visible()
            choices = panel.locator("[data-choice=college]")
            layout = choices.locator(".choice-option").evaluate_all(
                "nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})")
            assert layout[0][1] == layout[1][1] and layout[0][0] < layout[1][0]
            assert all(width >= 44 and height >= 44 for x,y,width,height in layout)
            foot = panel.locator("#jz-apply").bounding_box()
            assert foot["y"] >= 0 and 0 <= h - foot["y"] - foot["height"] <= 25
            choose(choices,"艺术学院")
            expect(panel.locator("#jz-apply")).to_contain_text("2")
            if w==390: capture("filter-selected-390")
            group = panel.locator("[data-choice=type]")
            group.locator(".choice-head").press("ArrowDown")
            expect(group.get_by_role("radio", name="全部类型")).to_be_focused()
            page.keyboard.press("ArrowRight")
            expect(group.get_by_role("radio",name="智能体")).to_have_attribute("aria-checked","true")
            panel.locator("[data-act=clear-filters]").click()
            expect(panel.locator("#jz-apply")).to_have_text("查看 9 件作品")
            page.keyboard.press("Escape")
            expect(panel).to_be_hidden()
            expect(main.locator("[data-act=filters]")).to_be_focused()
            report["viewports"].append({"width":w, "height":h, "optionSize":layout[0][2:],
                                         "applyBottomPx":foot["y"]+foot["height"]})
        page.set_viewport_size({"width":390,"height":844})
        page.keyboard.press("Control+k")
        rail = main.locator(".pr-facets .plaza-categories")
        first = rail.locator("button").first
        first.focus(); first.press("End")
        last = rail.locator("button").last
        expect(last).to_be_focused()
        assert rail.evaluate("n=>n.scrollLeft>0")
        expect(last).to_have_attribute("aria-pressed","false")
        last.press("Enter")
        expect(last).to_have_attribute("aria-pressed","true")
        expect(main.locator(".filter-summary")).to_have_text("安卓应用")
        assert rail.evaluate("n=>n.scrollLeft>0")
        capture("search-types-390")
        trigger = main.locator("[data-act=filters]")
        trigger.click()
        choose(page.locator("#jz-filters [data-choice=college]"),"艺术学院")
        page.locator("#jz-filters [data-act=cancel-filters]").click()
        expect(main.locator(".filter-summary")).to_have_text("安卓应用")
        trigger.click()
        choose(page.locator("#jz-filters [data-choice=college]"),"艺术学院")
        page.locator("#jz-apply").click()
        expect(main.locator(".filter-summary")).to_contain_text("艺术学院")
        expect(trigger).to_be_focused()
        page.locator('.dockbtn[data-id="1"]').click()
        sort = main.locator(".dir-sort button,.dir-filter,.dir-period-button")
        directory_buttons = sort.evaluate_all("rows=>rows.map(n=>[n.offsetWidth,n.offsetHeight])")
        assert len(directory_buttons) >= 5 and all(min(size)>=44 for size in directory_buttons)
        report["directoryControlsPx"] = directory_buttons
        page.locator(".dockbtn[data-act=compose-menu]").click()
        page.locator("#planet-compose-sheet [data-compose-route=newpost]").click()
        form = main.locator('form[data-form=forum-post]')
        kind = form.locator('[data-choice=kind]')
        head = kind.locator('.choice-head')
        expect(form.locator('select[name=kind]')).to_have_count(1)
        form.evaluate("""f=>{
            const s=f.elements.kind;
            s.value='比赛组队'; s.dispatchEvent(new Event('change',{bubbles:true}));
        }""")
        expect(kind.locator('.choice-current')).to_have_text('比赛组队')
        form.evaluate("f=>f.reset()")
        expect(kind.locator('.choice-current')).to_have_text('观点评价')
        head.press("ArrowDown")
        page.keyboard.press("End")
        selected = kind.get_by_role("radio",name="经验分享")
        expect(selected).to_be_focused()
        page.keyboard.press("Space")
        expect(head).to_be_focused()
        expect(head).to_have_attribute("aria-expanded","false")
        assert form.evaluate("f=>new FormData(f).getAll('kind')")==["经验分享"]
        form.locator('[name=title]').fill("筛选器验收草稿")
        form.locator('[name=text]').fill("通过表单选择讨论类型与关联作品。")
        ref = form.locator('[data-choice=ref]')
        choose(ref,"校园智能助手")
        assert form.evaluate("f=>new FormData(f).get('ref')")=="campus-ai"
        head.click()
        expect(head).to_have_attribute("aria-expanded","true")
        page.keyboard.press("Escape")
        expect(head).to_be_focused()
        expect(head).to_have_attribute("aria-expanded","false")
        head.click()
        assert page.evaluate("window.jianzBack()")
        expect(head).to_be_focused()
        expect(head).to_have_attribute("aria-expanded","false")
        head.click(); form.locator('[name=title]').click()
        expect(head).to_have_attribute("aria-expanded","false")
        head.click(); head.scroll_into_view_if_needed()
        capture("article-type-390")
        form.locator('[type=submit]').tap()
        expect(main.locator(".social-card").first).to_contain_text("经验分享")
        expect(main).to_contain_text("筛选器验收草稿")
        expect(main).to_contain_text("校园智能助手")
        assert not errors,errors
        report["checks"]=["双列选项触控尺寸与固定提交区","筛选即时计数、重置、取消、应用与焦点返回",
                          "类别键盘聚焦、滚动、选择及重绘保位","表单原生 select 与唯一 FormData 值",
                          "内联选择器 Escape、Android 返回钩子、外部点击收起",
                          "论坛文章选择类型、关联作品并实际提交"]
        browser.close()
    path=output/"controls.json"
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--html",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    verify(args.html,args.out)
