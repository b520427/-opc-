"""Exercise local chat media and work sharing through real browser controls.

Accept an HTTP(S) app URL or a built HTML path. Local HTML is served temporarily
on loopback so public-link behavior is exercised under the same URL protocol.
REVIEW_TEAM_URL admits fresh isolated contexts to the gated public site. No
reviewer nickname or team review note is created. Fault-injected storage,
clipboard and native-share cases are explicitly test doubles, not OS delivery.
"""
import argparse
import functools
import json
import os
import re
import sys
import threading
import traceback
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from test_nov25_feedback import (
    COLORS, action, capture, centered_hit, matches_art, open_global_publish,
    route, sample_png, submit, upload,
)
from test_team_review import origin, page_for, press


ROOT = Path(__file__).resolve().parents[3]
KEY = "jianz.workspace.v1"
SHEET = "#planet-message-sheet"
VIEWER = "#planet-message-viewer"
SHARE = "#planet-share-sheet"
OWN_TITLE = "聊天作品卡验收"
PUBLIC_ID = "field"
PUBLIC_TITLE = "石迹手记"
STEP = "configure"
ADAPTER = None


def step(message):
    global STEP
    STEP = message
    print(message, flush=True)


def click(control, mobile):
    control.scroll_into_view_if_needed()
    centered_hit(control)
    press(control, mobile)


def visible_box(node):
    expect(node).to_be_visible()
    rect = node.bounding_box()
    viewport = node.page.viewport_size
    assert rect and rect["x"] >= -1 and rect["y"] >= -1, "Control begins outside viewport"
    assert rect["x"] + rect["width"] <= viewport["width"] + 1, "Control extends beyond viewport width"
    assert rect["y"] + rect["height"] <= viewport["height"] + 1, "Control extends below viewport"
    return rect


def visible_share_status(panel):
    """An alert must be inside the scroll viewport, not merely CSS-visible."""
    return panel.evaluate("""el => {
      const status=el.querySelector('.ps-status'), viewport=status.closest('.ps-content')||el;
      const a=status.getBoundingClientRect(), b=viewport.getBoundingClientRect();
      return a.height>0 && a.top>=b.top-1 && a.bottom<=b.bottom+1;
    }""")


def plaza_dock(page):
    expect(page.locator('.dock [data-act=tab][data-id="1"]')).to_have_attribute("aria-current","page")
    assert float(page.locator(".dock .track").evaluate("el=>getComputedStyle(el).getPropertyValue('--dock-position')")) == 1


def background_scroll(page):
    return page.evaluate("""() => [document.scrollingElement.scrollTop,
      document.querySelector('#jz-pocket-062 main').scrollTop]""")


def assert_share_feedback(page, panel, background):
    page.wait_for_function("""() => {const s=document.querySelector('#planet-share-sheet .ps-status'),
      c=s.closest('.ps-content'),a=s.getBoundingClientRect(),b=c.getBoundingClientRect();
      return a.top>=b.top-1 && a.bottom<=b.bottom+1;}""")
    assert visible_share_status(panel), "Share feedback was clipped inside the scroll viewport"
    assert background_scroll(page) == background, "Showing share feedback scrolled the background"


def app_thread(page, peer="lab"):
    return page.evaluate("(key) => JSON.parse(localStorage.getItem(key) || '{}').threads || {}", KEY).get(peer, [])


def quota_once(page):
    """One failed real save; the following click retries the ordinary API."""
    return page.evaluate("""key => {
        const before=localStorage.getItem(key), original=Storage.prototype.setItem;
        window.__qaQuotaFaults=0;
        Storage.prototype.setItem=function(name,value) {
            if(this!==localStorage || name!==key) return original.call(this,name,value);
            Storage.prototype.setItem=original;
            window.__qaQuotaFaults++;
            throw new DOMException('QA storage limit','QuotaExceededError');
        };
        return before;
    }""", KEY)


def unchanged_after_quota(page, before):
    assert page.evaluate("window.__qaQuotaFaults") == 1, "The intended save never hit the storage fault"
    assert page.evaluate("key=>localStorage.getItem(key)", KEY) == before, "A failed save changed persisted data"


def home_tab(page, mobile):
    """Follow real back controls when a secondary page hides the main dock."""
    for _ in range(8):
        if page.locator('[data-act="tab"][data-id="0"]:visible').count():
            action(page, mobile, "tab", "0")
            route(page, "home")
            return
        action(page, mobile, "back")
    raise AssertionError("No primary dock after returning through eight secondary pages")


def open_chat(page, mobile, peer="lab"):
    home_tab(page, mobile)
    action(page, mobile, "inbox")
    action(page, mobile, "dm", peer)
    route(page, "chat")
    expect(page.locator(".ac-chat-note")).to_contain_text("本机")
    return page.locator(".ac-compose")


def open_media(page, mobile, kind):
    click(page.locator('[data-msg-action=tools]'), mobile)
    click(page.locator(f'[data-msg-action={kind}]'), mobile)
    panel = page.locator(SHEET)
    expect(panel).to_be_visible()
    assert panel.evaluate("el=>getComputedStyle(el).animationName") == "none", "Reduced-motion sheet still animates"
    visible_box(panel.locator('[data-mm=close]'))
    return panel


def choose_images(page, panel, mobile, files):
    with page.expect_file_chooser() as chosen:
        click(panel.locator('[data-mm=choose-images]'), mobile)
    chosen.value.set_files(files)


def text_and_emoji(page, mobile, screens, label):
    form = open_chat(page, mobile)
    field = form.locator("[name=text]")
    before = len(app_thread(page))
    field.fill("保存失败时不能消失的消息")
    snapshot = quota_once(page)
    click(form.locator('[type=submit]'), mobile)
    expect(page.locator(".ac-chat-foot .formerror")).to_contain_text("保存失败")
    expect(field).to_have_value("保存失败时不能消失的消息")
    unchanged_after_quota(page, snapshot)
    assert len(app_thread(page)) == before
    click(form.locator('[type=submit]'), mobile)
    expect(field).to_have_value("")
    assert len(app_thread(page)) == before + 1
    field.fill("好")
    field.press("End")
    click(form.locator('[data-msg-action=emoji]'), mobile)
    click(page.get_by_role("button", name="微笑", exact=True), mobile)
    expect(field).to_have_value("好😊")
    click(form.locator('[type=submit]'), mobile)
    expect(page.locator(".ac-turn.out").last).to_contain_text("好😊")
    capture(page, screens, label + "-emoji-sent")
    page.reload(wait_until="domcontentloaded")
    open_chat(page, mobile)
    expect(page.locator(".ac-turn.out").last).to_contain_text("好😊")
    assert len(app_thread(page)) == before + 2


def images(page, mobile, screens, label):
    open_chat(page, mobile)
    initial = app_thread(page)
    panel = open_media(page, mobile, "images")
    expect(panel.locator('[data-mm=send-images]')).to_be_disabled()
    choose_images(page, panel, mobile, [{"name":"bad.txt","mimeType":"text/plain","buffer":b"not an image"}])
    expect(panel.get_by_role("alert")).to_contain_text("JPG")
    choose_images(page, panel, mobile, [sample_png("sample-a.png", COLORS), sample_png("sample-b.png", COLORS[::-1])])
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    matches_art(panel.locator(".mm-image-item img").first, COLORS)
    matches_art(panel.locator(".mm-image-item img").last, COLORS[::-1])
    choose_images(page, panel, mobile, [sample_png("c.png", COLORS), sample_png("d.png", COLORS)])
    expect(panel.get_by_role("alert")).to_contain_text("3")
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    choose_images(page, panel, mobile, [{"name":"broken.jpg","mimeType":"image/jpeg","buffer":b"bad JPEG"}])
    expect(panel.get_by_role("alert")).to_contain_text("无法读取")
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    click(panel.locator('[data-mm=preview-draft]').first, mobile)
    viewer = page.locator(VIEWER)
    expect(viewer).to_be_visible()
    matches_art(viewer.locator(".mm-view-stage img"), COLORS)
    click(viewer.locator('[data-mv=next]'), mobile)
    matches_art(viewer.locator(".mm-view-stage img"), COLORS[::-1])
    click(viewer.locator('[data-mv=close]'), mobile)
    expect(viewer).to_be_hidden()
    expect(panel).to_be_visible()
    click(panel.locator('[data-mm=remove-image]').last, mobile)
    expect(panel.locator(".mm-image-item")).to_have_count(1)
    choose_images(page, panel, mobile, [sample_png("sample-b.png", COLORS[::-1])])
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    panel.locator('[name=messageNote]').fill("这两张图一起检查")
    capture(page, screens, label + "-image-preview")
    # Cancel preserves the pending selection for a second visit, but sends no message.
    click(panel.locator('[data-mm=close]'), mobile)
    expect(panel).to_be_hidden()
    expect(page.locator('[data-msg-action=tools]')).to_be_focused()
    assert app_thread(page) == initial
    panel = open_media(page, mobile, "images")
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    expect(panel.locator('[name=messageNote]')).to_have_value("这两张图一起检查")
    snapshot = quota_once(page)
    click(panel.locator('[data-mm=send-images]'), mobile)
    expect(panel.get_by_role("alert")).to_contain_text("内容已保留")
    unchanged_after_quota(page, snapshot)
    expect(panel.locator(".mm-image-item")).to_have_count(2)
    expect(panel.locator('[name=messageNote]')).to_have_value("这两张图一起检查")
    assert app_thread(page) == initial
    click(panel.locator('[data-mm=send-images]'), mobile)
    expect(panel).to_be_hidden()
    records = app_thread(page)[len(initial):]
    assert [r["kind"] for r in records] == ["image", "image", "text"], "Batch did not save atomically"
    assert records[-1]["text"] == "这两张图一起检查"
    assert len({r["time"] for r in records}) == 1
    expect(page.locator(".ac-image-message")).to_have_count(2)
    click(page.locator(".ac-image-message").last, mobile)
    matches_art(page.locator(VIEWER + " .mm-view-stage img"), COLORS[::-1])
    click(page.locator(VIEWER + " [data-mv=close]"), mobile)
    page.reload(wait_until="domcontentloaded")
    open_chat(page, mobile)
    expect(page.locator(".ac-image-message")).to_have_count(2)
    matches_art(page.locator(".ac-image-message img").first, COLORS)
    capture(page, screens, label + "-image-chat-reloaded")
    panel = open_media(page, mobile, "images")
    expect(panel.locator(".mm-image-item")).to_have_count(0)
    expect(panel.locator('[name=messageNote]')).to_have_value("")
    click(panel.locator('[data-mm=close]'), mobile)


def work_cards(page, mobile, screens, label):
    open_chat(page, mobile)
    panel = open_media(page, mobile, "works")
    expect(panel.get_by_text("还没有自己的作品", exact=True)).to_be_visible()
    click(panel.locator('[data-mm=scope][data-scope=all]'), mobile)
    search = panel.locator('[name=chatWorkSearch]')
    search.fill("不存在的作品名称")
    expect(panel.get_by_text("没有找到匹配作品", exact=True)).to_be_visible()
    search.fill(PUBLIC_TITLE)
    click(panel.locator(f'[data-mm=select-work][data-work="{PUBLIC_ID}"]'), mobile)
    panel.locator('[name=messageNote]').fill("先看这件公开作品")
    click(panel.locator('[data-mm=send-work]'), mobile)
    expect(panel).to_be_hidden()
    public_card = page.locator(f'.ac-work-message[data-work="{PUBLIC_ID}"]')
    expect(public_card).to_contain_text(PUBLIC_TITLE)
    click(public_card, mobile)
    route(page, "detail")
    expect(page.locator(".detailtitle h2")).to_have_text(PUBLIC_TITLE)
    action(page, mobile, "back")
    route(page, "chat")
    home_tab(page, mobile)
    form = open_global_publish(page, mobile)
    for name, value in {"title":OWN_TITLE,"short":"用于验证自有作品卡片","desc":"图片封面和作品信息需要随聊天卡片持久化。",
                        "url":"https://example.com/own-demo"}.items():
        form.locator(f'[name="{name}"]').fill(value)
    upload(form, "my-cover.png", COLORS)
    submit(form, mobile)
    route(page, "detail")
    work_id = page.evaluate("key=>JSON.parse(localStorage.getItem(key)).own.find(x=>x.title==='聊天作品卡验收').id", KEY)
    open_chat(page, mobile)
    panel = open_media(page, mobile, "works")
    expect(panel.locator('[data-mm=scope][data-scope=mine]')).to_have_attribute("aria-pressed", "true")
    click(panel.locator(f'[data-mm=select-work][data-work="{work_id}"]'), mobile)
    panel.locator('[name=messageNote]').fill("自己的作品")
    snapshot = quota_once(page)
    click(panel.locator('[data-mm=send-work]'), mobile)
    expect(panel.get_by_role("alert")).to_contain_text("内容已保留")
    unchanged_after_quota(page, snapshot)
    expect(panel.locator('[name=messageNote]')).to_have_value("自己的作品")
    click(panel.locator('[data-mm=send-work]'), mobile)
    expect(panel).to_be_hidden()
    own_card = page.locator(f'.ac-work-message[data-work="{work_id}"]')
    matches_art(own_card.locator("img"), COLORS)
    click(own_card, mobile)
    route(page, "detail")
    trigger = page.locator(f'[data-work-share="{work_id}"]')
    click(trigger, mobile)
    sharing = page.locator(SHARE)
    expect(sharing.locator('[data-share-action=copy]')).to_contain_text("复制介绍")
    expect(sharing).to_contain_text("只保存在本机")
    page.evaluate("""() => { window.__qaCopy=''; Object.defineProperty(navigator,'clipboard',
      {configurable:true,value:{writeText:async text=>{window.__qaCopy=text}}}); }""")
    click(sharing.locator('[data-share-action=copy]'), mobile)
    page.wait_for_function("window.__qaCopy.length>0")
    assert OWN_TITLE in page.evaluate("window.__qaCopy")
    assert "#work=" not in page.evaluate("window.__qaCopy"), "Local work acquired a fake public URL"
    click(sharing.locator('[data-share-action=close]').first, mobile)
    page.reload(wait_until="domcontentloaded")
    open_chat(page, mobile)
    expect(page.locator(f'.ac-work-message[data-work="{work_id}"]')).to_contain_text(OWN_TITLE)
    matches_art(page.locator(f'.ac-work-message[data-work="{work_id}"] img'), COLORS)
    capture(page, screens, label + "-work-cards")
    # Retain a historical message whose source work no longer exists.
    page.evaluate("""([key,id])=>{const s=JSON.parse(localStorage.getItem(key));
      s.own=s.own.filter(w=>w.id!==id);localStorage.setItem(key,JSON.stringify(s));}""", [KEY, work_id])
    page.reload(wait_until="domcontentloaded")
    open_chat(page, mobile)
    removed = page.locator(f'.ac-work-message[data-work="{work_id}"]')
    expect(removed).to_contain_text("作品已不可用")
    click(removed, mobile)
    route(page, "chat")
    expect(page.locator("#jz-toast")).to_contain_text("作品已不可用")


def chat_scrolling(page, mobile, screens, label):
    form = open_chat(page, mobile)
    transcript = page.locator(".ac-talk-scroll")
    field = form.locator("[name=text]")
    for number in range(10):
        field.fill(f"第 {number + 1} 条滚动验收消息\n第二行检查换行、头像对齐与正文宽度。\n第三行保留完整内容。")
        click(form.locator('[type=submit]'), mobile)
    page.wait_for_function("""() => {const el=document.querySelector('.ac-talk-scroll');
      return el.scrollHeight>el.clientHeight && el.scrollHeight-el.scrollTop-el.clientHeight<2;}""")
    header_before = visible_box(page.locator(".ac-chat-head"))
    footer_before = visible_box(page.locator(".ac-chat-foot"))
    bounds = visible_box(transcript)
    assert bounds["height"] > 60, "Transcript lost its useful reading space"
    assert transcript.evaluate("el=>el.scrollWidth<=el.clientWidth+1"), "Chat has horizontal overflow"
    assert page.locator("#jz-pocket-062 main").evaluate("el=>el.scrollTop===0")
    transcript.evaluate("el=>el.scrollTo({top:0,behavior:'instant'})")
    expect(page.locator(".ac-turn.out").first).to_be_visible()
    assert visible_box(page.locator(".ac-chat-head")) == header_before
    assert visible_box(page.locator(".ac-chat-foot")) == footer_before
    action(page, mobile, "back")
    route(page, "inbox")
    action(page, mobile, "dm", "lab")
    route(page, "chat")
    assert transcript.evaluate("el=>el.scrollTop") == 0, "Returning to a chat lost its reading position"
    field.fill("从历史消息位置发送后应滚到最后")
    click(form.locator('[type=submit]'), mobile)
    page.wait_for_function("""() => {const el=document.querySelector('.ac-talk-scroll');
      return el.scrollHeight-el.scrollTop-el.clientHeight<2;}""")
    capture(page, screens, label + "-chat-scroll")
    # A smaller viewport exercises resizing geometry, not a physical OS keyboard.
    previous = page.viewport_size
    page.set_viewport_size({"width":previous["width"],"height":300})
    field.fill("缩小视口后仍可输入\n第二行\n第三行\n第四行")
    for control in (field, form.locator('[type=submit]'), form.locator('[data-msg-action=tools]')):
        visible_box(control)
        centered_hit(control)
    assert page.locator(".ac-talk-scroll").bounding_box()["height"] > 20
    click(form.locator('[type=submit]'), mobile)
    page.set_viewport_size(previous)
    capture(page, screens, label + "-chat-resize")


def public_detail(page, mobile):
    home_tab(page, mobile)
    action(page, mobile, "tab", "1")
    click(page.locator(f'main [data-act=open][data-id="{PUBLIC_ID}"]').first, mobile)
    route(page, "detail")
    expect(page.locator(".detailtitle h2")).to_have_text(PUBLIC_TITLE)


def share_work(page, mobile, screens, label):
    # Reading the existing conversation persists its ordinary initial messages.
    # This gives the transactional comparison a baseline independent of seeds.
    open_chat(page, mobile, "teacher")
    public_detail(page, mobile)
    opener = page.locator(f'[data-work-share="{PUBLIC_ID}"]')
    click(opener, mobile)
    panel = page.locator(SHARE)
    expect(panel).to_have_attribute("data-pane", "hub")
    assert panel.evaluate("el=>getComputedStyle(el).animationName") == "none"
    click(panel.locator('[data-share-action=contacts]'), mobile)
    query = panel.get_by_role("searchbox", name="搜索联系人")
    query.fill("这个名字不存在")
    expect(panel.get_by_text("没有找到联系人", exact=True)).to_be_visible()
    query.fill("赵老师")
    click(panel.locator('[data-share-peer=teacher]'), mobile)
    expect(panel).to_have_attribute("data-pane", "confirm")
    panel.locator("#ps-note").fill("推荐一起试试这件作品")
    initial = app_thread(page, "teacher")
    snapshot = quota_once(page)
    background = background_scroll(page)
    click(panel.locator('[data-share-action=send]'), mobile)
    expect(panel.locator(".ps-status")).to_contain_text("未能保存")
    assert_share_feedback(page,panel,background)
    unchanged_after_quota(page, snapshot)
    expect(panel.locator("#ps-note")).to_have_value("推荐一起试试这件作品")
    assert app_thread(page, "teacher") == initial
    click(panel.locator('[data-share-action=send]'), mobile)
    expect(panel).to_have_attribute("data-pane", "sent")
    records = app_thread(page, "teacher")[len(initial):]
    assert [r["kind"] for r in records] == ["work","text"]
    assert records[0]["work"]["id"] == PUBLIC_ID and records[1]["text"] == "推荐一起试试这件作品"
    click(panel.locator('[data-share-action=view-chat]'), mobile)
    route(page, "chat")
    expect(page.locator(".ac-chat-head h1")).to_have_text("赵老师")
    expect(page.locator(".ac-turn.out").last).to_contain_text("推荐一起试试这件作品")
    click(page.locator(f'.ac-work-message[data-work="{PUBLIC_ID}"]'), mobile)
    route(page, "detail")
    page.reload(wait_until="domcontentloaded")
    route(page, "detail")
    expect(page.locator(".detailtitle h2")).to_have_text(PUBLIC_TITLE)
    click(page.locator(f'[data-work-share="{PUBLIC_ID}"]'), mobile)
    click(panel.locator('[data-share-action=quote]'), mobile)
    route(page, "newpost")
    expect(page.locator('form [name=ref]')).to_have_value(PUBLIC_ID)
    capture(page, screens, label + "-share-forum")
    action(page, mobile, "back")
    route(page, "detail")


def external_share(page, mobile, screens, label):
    public_detail(page, mobile)
    click(page.locator(f'[data-work-share="{PUBLIC_ID}"]'), mobile)
    panel = page.locator(SHARE)
    page.evaluate("""() => {
      window.__qaNative=[];window.__qaCopy='';
      Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});
      Object.defineProperty(navigator,'share',{configurable:true,value:async data=>{
        window.__qaNative.push(data);throw new DOMException('user cancelled','AbortError');
      }});
      Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{window.__qaCopy=text}}});
    }""")
    click(panel.locator('[data-share-action=native]'), mobile)
    page.wait_for_function("window.__qaNative.length===1")
    expect(panel).to_have_attribute("data-pane", "hub")
    expect(panel.locator(".ps-status")).to_be_empty()
    assert page.evaluate("window.__qaNative[0].url.endsWith('#work=field')")
    click(panel.locator('[data-share-action=copy]'), mobile)
    expect(panel.locator(".ps-status")).to_contain_text("已复制")
    copied = page.evaluate("window.__qaCopy")
    parts = urlsplit(copied)
    assert parts.fragment == "work=field" and not parts.query and not parts.username
    page.evaluate("""() => {Object.defineProperty(navigator,'clipboard',{configurable:true,
      value:{writeText:async ()=>{throw new DOMException('denied','NotAllowedError')}}});}""")
    click(panel.locator('[data-share-action=copy]'), mobile)
    expect(panel).to_have_attribute("data-pane", "copy")
    field = panel.locator(".ps-copy-field")
    expect(field).to_have_value(copied)
    assert field.get_attribute("readonly") is not None
    click(panel.locator('[data-share-action=select-copy]'), mobile)
    assert field.evaluate("el=>el.selectionEnd-el.selectionStart===el.value.length")
    click(panel.locator('[data-share-action=close]').first, mobile)
    expect(panel).to_be_hidden()
    expect(page.locator(f'[data-work-share="{PUBLIC_ID}"]')).to_be_focused()
    # A clean context has none of the sender's local data, but can open the catalog link.
    context = page.context.browser.new_context(viewport=page.viewport_size, locale="zh-CN", reduced_motion="reduce")
    try:
        fresh = admitted_page(context, copied)
        fresh.goto(copied, wait_until="domcontentloaded")
        route(fresh, "detail")
        expect(fresh.locator(".detailtitle h2")).to_have_text(PUBLIC_TITLE)
        assert not fresh.evaluate("key=>JSON.parse(localStorage.getItem(key)||'{}').own?.length", KEY)
        fresh.reload(wait_until="domcontentloaded")
        route(fresh, "detail")
        action(fresh, False, "back")
        route(fresh, "discover")
        plaza_dock(fresh)
        assert not urlsplit(fresh.url).fragment
        invalid = copied.split("#",1)[0] + "#work=not-a-catalog-work"
        fresh.goto(invalid, wait_until="domcontentloaded")
        route(fresh, "discover")
        expect(fresh.locator("#jz-toast")).to_contain_text("暂时无法打开")
        fresh.goto("about:blank")
        fresh.goto(invalid, wait_until="domcontentloaded")
        route(fresh, "home")
        expect(fresh.locator("#jz-toast")).to_contain_text("暂时无法打开")
        # Entering a link from an already open home must move the dock as well.
        fresh.goto(copied, wait_until="domcontentloaded")
        route(fresh, "detail")
        action(fresh, False, "back")
        route(fresh, "discover")
        plaza_dock(fresh)
        # Use the actual logout controls before opening a cold shared link.
        home_tab(fresh,False)
        action(fresh,False,"tab","3")
        action(fresh,False,"settings")
        action(fresh,False,"session")
        action(fresh,False,"confirm-logout")
        route(fresh,"login")
        fresh.goto("about:blank")
        fresh.goto(copied, wait_until="domcontentloaded")
        route(fresh, "login")
        click(fresh.locator('form[data-form=login] [type=submit]'),False)
        route(fresh, "detail")
        expect(fresh.locator(".detailtitle h2")).to_have_text(PUBLIC_TITLE)
        action(fresh,False,"back")
        route(fresh,"discover")
        plaza_dock(fresh)
    finally:
        context.close()
    # Demonstration outcomes stay explicitly labelled and never call an external provider.
    click(page.locator(f'[data-work-share="{PUBLIC_ID}"]'), mobile)
    click(panel.locator('[data-share-action=wechat]'), mobile)
    expect(panel).to_contain_text("演示")
    click(panel.locator('[data-share-target=timeline]'), mobile)
    expect(panel.locator('[data-share-target=timeline]')).to_have_attribute("aria-pressed", "true")
    click(panel.locator(".ps-demo-options summary"), mobile)
    panel.locator('[name=share-demo-result][value=cancel]').check()
    click(panel.locator('[data-share-action=demo-share]'), mobile)
    expect(panel).to_be_hidden()
    route(page, "detail")
    assert "演示成功" not in page.locator("#jz-toast").text_content()
    click(page.locator(f'[data-work-share="{PUBLIC_ID}"]'), mobile)
    click(panel.locator('[data-share-action=wechat]'), mobile)
    click(panel.locator(".ps-demo-options summary"), mobile)
    panel.locator('[name=share-demo-result][value=failure]').check()
    background = background_scroll(page)
    click(panel.locator('[data-share-action=demo-share]'), mobile)
    expect(panel.locator(".ps-status.is-error")).to_be_visible()
    assert_share_feedback(page,panel,background)
    expect(panel.locator('[data-share-action=demo-share]')).to_contain_text("重试")
    capture(page, screens, label + "-wechat-failure")
    panel.locator('[name=share-demo-result][value=success]').check()
    click(panel.locator('[data-share-action=demo-share]'), mobile)
    expect(panel).to_be_hidden()
    route(page, "detail")
    expect(page.locator("#jz-toast")).to_contain_text("演示成功，未实际发送")
    assert page.evaluate("window.__qaNative.length") == 1, "WeChat demo called the native share provider"


def motion_races(page, mobile, screens, label):
    public_detail(page, mobile)
    opener = page.locator(f'[data-work-share="{PUBLIC_ID}"]')
    click(opener, mobile)
    panel = page.locator(SHARE)
    assert panel.evaluate("el=>getComputedStyle(el).animationName") != "none", "Normal motion was accidentally disabled"
    click(panel.locator('[data-share-action=wechat]'), mobile)
    # The old 320ms demo callback must not close a newly entered share pane.
    # Hold this one timer so browser/CI speed cannot miss the intended race.
    page.evaluate("""() => {
      window.__qaOriginalTimeout=window.setTimeout;window.__qaDemoFinish=null;
      window.setTimeout=function(callback,delay,...args) {
        if(delay===320 && !window.__qaDemoFinish) {
          window.__qaDemoFinish=()=>callback(...args);
          return window.__qaOriginalTimeout(()=>{},delay);
        }
        return window.__qaOriginalTimeout(callback,delay,...args);
      };
    }""")
    click(panel.locator('[data-share-action=demo-share]'), mobile)
    expect(panel.locator('[data-share-action=demo-share]')).to_be_disabled()
    page.wait_for_function("typeof window.__qaDemoFinish==='function'")
    click(panel.locator('[data-share-action=back]'), mobile)
    click(panel.locator('[data-share-action=wechat]'), mobile)
    page.evaluate("""() => {
      window.setTimeout=window.__qaOriginalTimeout;
      window.__qaDemoFinish();
    }""")
    expect(panel).to_be_visible()
    expect(panel).to_have_attribute("data-pane", "wechat")
    expect(panel.locator('[data-share-action=demo-share]')).to_be_enabled()
    expect(panel.locator(".ps-status")).to_be_empty()
    click(panel.locator('[data-share-action=back]'), mobile)
    page.evaluate("""() => {
      window.__qaNativeCalls=0;
      Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});
      Object.defineProperty(navigator,'share',{configurable:true,value:()=>new Promise((resolve,reject)=>{
        window.__qaNativeCalls++;window.__qaShareReject=reject;
      })});
      Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>new Promise((resolve,reject)=>{
        window.__qaCopyResolve=resolve;window.__qaCopyReject=reject;
      })}});
    }""")
    click(panel.locator('[data-share-action=native]'), mobile)
    page.wait_for_function("window.__qaNativeCalls===1")
    click(panel.locator('[data-share-action=close]').first, mobile)
    expect(panel).to_be_hidden()
    expect(opener).to_be_focused()
    click(opener, mobile)
    click(panel.locator('[data-share-action=wechat]'), mobile)
    page.evaluate("window.__qaShareReject(new DOMException('late native rejection','NotAllowedError'))")
    expect(panel.locator(".ps-status")).to_be_empty()
    expect(panel.locator('[data-share-action=demo-share]')).to_be_enabled()
    click(panel.locator('[data-share-action=back]'), mobile)
    click(panel.locator('[data-share-action=copy]'), mobile)
    page.wait_for_function("typeof window.__qaCopyResolve==='function'")
    click(panel.locator('[data-share-action=wechat]'), mobile)
    page.evaluate("window.__qaCopyResolve()")
    expect(panel.locator(".ps-status")).to_be_empty()
    click(panel.locator('[data-share-action=back]'), mobile)
    page.evaluate("window.__qaCopyReject=null")
    click(panel.locator('[data-share-action=copy]'), mobile)
    page.wait_for_function("typeof window.__qaCopyReject==='function'")
    click(panel.locator('[data-share-action=wechat]'), mobile)
    page.evaluate("window.__qaCopyReject(new DOMException('late clipboard rejection','NotAllowedError'))")
    expect(panel).to_have_attribute("data-pane", "wechat")
    expect(panel.locator(".ps-status")).to_be_empty()
    click(panel.locator(".ps-demo-options summary"), mobile)
    panel.locator('[name=share-demo-result][value=failure]').check()
    background = background_scroll(page)
    click(panel.locator('[data-share-action=demo-share]'), mobile)
    expect(panel.locator(".ps-status.is-error")).to_be_visible()
    assert_share_feedback(page,panel,background)
    panel.locator('[name=share-demo-result][value=success]').check()
    # A current demo completion still closes with an honest local-only result.
    click(panel.locator('[data-share-action=demo-share]'), mobile)
    expect(panel).to_be_hidden()
    route(page, "detail")
    expect(page.locator("#jz-toast")).to_contain_text("演示成功，未实际发送")
    expect(opener).to_be_focused()
    capture(page, screens, label + "-motion-race-return")
    # Image sheet/viewer close animations must also leave a visible focus target.
    open_chat(page, mobile)
    click(page.locator('[data-msg-action=tools]'), mobile)
    click(page.locator('[data-msg-action=images]'), mobile)
    media = page.locator(SHEET)
    expect(media).to_be_visible()
    choose_images(page, media, mobile, [sample_png("motion-preview.png",COLORS)])
    click(media.locator('[data-mm=preview-draft]'), mobile)
    viewer = page.locator(VIEWER)
    expect(viewer).to_be_visible()
    click(viewer.locator('[data-mv=close]'), mobile)
    expect(viewer).to_be_hidden()
    expect(media.locator('[data-mm=preview-draft]')).to_be_focused()
    click(media.locator('[data-mm=close]'), mobile)
    expect(media).to_be_hidden()
    expect(page.locator('[data-msg-action=tools]')).to_be_focused()


SCENARIOS = {"text":text_and_emoji,"images":images,"works":work_cards,"scroll":chat_scrolling,
             "share":share_work,"external":external_share,"motion":motion_races}
DEVICES = {
    "compact":({"width":320,"height":425},True),
    "phone":({"width":441,"height":544},True),
    "large-phone":({"width":588,"height":693},True),
    "desktop":({"width":1366,"height":880},False),
}


def admitted_page(context, url):
    invite = os.getenv("REVIEW_TEAM_URL")
    origins = {origin(url)}
    if invite:
        parts = urlsplit(invite)
        if parts.path != "/team/join" or not parse_qs(parts.query).get("t"):
            raise ValueError("REVIEW_TEAM_URL must be the guided team invitation")
        origins.add(origin(invite))
    user, password = os.getenv("REVIEW_BASIC_USER"), os.getenv("REVIEW_BASIC_PASSWORD")
    page = page_for(context, origins, user, password)
    if invite:
        page.goto(invite, wait_until="domcontentloaded")
        assert origin(page.url) == origin(url) and urlsplit(page.url).path == "/team/ready"
    if ADAPTER:
        entry = context.request.get(url).text()
        source = re.search(r'<script defer src="([^"]+)" data-team-review-modal', entry)
        assert source, "Deployed review adapter was not found"
        context.route("**/" + source[1], lambda request: request.fulfill(
            path=str(ADAPTER), content_type="application/javascript"))
    return page


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def verify(target, scenarios, devices, screens):
    server = None
    if urlsplit(target).scheme not in ("http","https"):
        path = Path(target).resolve(strict=True)
        server = ThreadingHTTPServer(("127.0.0.1",0),functools.partial(QuietHandler,directory=str(path.parent)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        from urllib.parse import quote
        target = f"http://127.0.0.1:{server.server_port}/{quote(path.name)}"
    if screens:
        screens.mkdir(parents=True,exist_ok=True)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                for label in devices:
                    viewport,mobile=DEVICES[label]
                    for name in scenarios:
                        step(f"RUN {label} {name}")
                        context=browser.new_context(viewport=viewport,has_touch=mobile,is_mobile=mobile,
                            device_scale_factor=1,locale="zh-CN",timezone_id="Asia/Shanghai",
                            reduced_motion="no-preference" if name=="motion" else "reduce")
                        try:
                            page=admitted_page(context,target)
                            page.set_default_timeout(9000)
                            errors=[]
                            page.on("pageerror",lambda error:errors.append(type(error).__name__))
                            page.goto(target,wait_until="domcontentloaded")
                            route(page,"home")
                            SCENARIOS[name](page,mobile,screens,label)
                            assert not errors, f"Uncaught page errors: {errors}"
                        except Exception:
                            if screens:
                                try:
                                    capture(page,screens,f"failed-{label}-{name}")
                                except Exception as capture_error:
                                    print("Failure capture unavailable:",type(capture_error).__name__,flush=True)
                            raise
                        finally:
                            context.close()
                        print(f"PASS {label} {name}",flush=True)
            finally:
                browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target",nargs="?",default=os.getenv("NOV25_APP_URL") or str(ROOT/"灵感星球-首页预览.html"))
    parser.add_argument("--only",nargs="+",choices=SCENARIOS,default=list(SCENARIOS))
    parser.add_argument("--devices",nargs="+",choices=DEVICES,default=list(DEVICES))
    parser.add_argument("--screens",type=Path)
    parser.add_argument("--adapter",type=Path,help="Substitute the review adapter only in isolated QA contexts")
    args=parser.parse_args()
    ADAPTER = args.adapter.resolve(strict=True) if args.adapter else None
    for variable in ("DEBUG","PWDEBUG"):
        os.environ.pop(variable,None)
    try:
        verify(args.target,args.only,args.devices,args.screens)
    except Exception as error:
        frames=[f"{frame.name}:{frame.lineno}" for frame in traceback.extract_tb(error.__traceback__)
                if Path(frame.filename).resolve().parent==Path(__file__).resolve().parent]
        print(f"FAIL [{STEP}] {type(error).__name__} ({' > '.join(frames)})",file=sys.stderr,flush=True)
        if not os.getenv("REVIEW_TEAM_URL"):
            raise
        sys.exit(1)
