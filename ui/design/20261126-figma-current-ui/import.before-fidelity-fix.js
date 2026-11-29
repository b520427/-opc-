/* Export-only DOM staging. Product HTML, CSS, assets, and events stay unchanged. */
const states = [
  { key: "home", title: "01 / 首页 · 推荐", page: "home", steps: [], ready: ".planet-hero", note: "首屏品牌、搜索入口、分类与推荐作品。" },
  { key: "rank", title: "02 / 首页 · 排行", page: "home", steps: [["home-mode", "rank"]], ready: ".board-list", note: "排行榜选中状态与作品条目。" },
  { key: "discover", title: "03 / 作品广场", page: "discover", steps: [["tab", "1"]], ready: ".dir-grid", note: "搜索、分类、排序和作品网格。" },
  { key: "filters", title: "04 / 广场 · 筛选弹层", page: "discover", steps: [["tab", "1"], ["filters"]], ready: "#jz-filters[open]", note: "筛选分组、遮罩与操作按钮。" },
  { key: "search", title: "05 / 搜索 · 初始", page: "search", steps: [["global-search"]], ready: "form[data-form=search]", note: "输入框、历史与推荐搜索。" },
  { key: "search-focus", title: "06 / 搜索 · 聚焦", page: "search", steps: [["global-search"]], focus: "form[data-form=search] input[name=q]", ready: "form[data-form=search]", note: "聚焦描边与输入控件状态，不包含系统键盘。" },
  { key: "search-results", title: "07 / 搜索 · 结果", page: "search", steps: [["global-search"]], input: ["form[data-form=search] input[name=q]", "校园智能助手"], submit: "form[data-form=search]", ready: ".search-results [data-id=campus-ai]", note: "使用实际搜索词「校园智能助手」。" },
  { key: "detail", title: "08 / 作品详情", page: "detail", hash: "#work=campus-ai", steps: [], ready: ".detailtitle", note: "当前详情首屏及底部操作栏。" },
  { key: "share", title: "09 / 详情 · 分享弹层", page: "detail", hash: "#work=campus-ai", selectors: ["[data-work-share=campus-ai]"], steps: [], ready: "#planet-share-sheet[open]", note: "分享面板与渠道图标；不实际分享。" },
  { key: "experience", title: "10 / 在线体验", page: "experience", hash: "#work=campus-ai", steps: [["experience"]], ready: "form[data-form=trial]", note: "示例输入区域、提交按钮与说明。" },
  { key: "forum", title: "11 / 论坛社区", page: "forum", steps: [["tab", "2"]], ready: ".com-timeline", note: "社区导航、文章信息流与发布入口。" },
  { key: "compose", title: "12 / 发布 · 选择菜单", page: "home", steps: [["compose-menu"]], ready: "#planet-compose-sheet[open]", note: "双入口插画、背景遮罩与关闭操作。" },
  { key: "publish", title: "13 / 发布作品", page: "publish", steps: [["compose-menu"]], selectors: ["[data-compose-route=publish]"], ready: "form[data-form=publish]", note: "作品表单首屏；未提交任何内容。" },
  { key: "newpost", title: "14 / 写文章", page: "newpost", steps: [["tab", "2"], ["forum-new"]], ready: "form[data-form=forum-post]", note: "标题、正文输入和编辑器操作。" },
  { key: "mine", title: "15 / 个人中心", page: "mine", steps: [["tab", "3"]], ready: ".com-mine", note: "资料入口、数据摘要与作品列表。" },
  { key: "profile", title: "16 / 编辑资料", page: "profile", steps: [["tab", "3"], ["profile"]], ready: "#ac-profile-form", note: "头像、资料输入和保存控件；未保存。" },
  { key: "profile-focus", title: "17 / 资料 · 输入聚焦", page: "profile", steps: [["tab", "3"], ["profile"]], focus: "#ac-profile-form [name=name]", ready: "#ac-profile-form", note: "当前姓名输入框的实际聚焦视觉。" },
  { key: "inbox", title: "18 / 私信列表", page: "inbox", steps: [["inbox"]], ready: ".ac-inbox", note: "会话头像、时间与消息摘要。" },
  { key: "chat", title: "19 / 私信会话", page: "chat", steps: [["inbox"], ["dm", "teacher"]], ready: ".ac-compose", note: "聊天气泡、输入区域与工具按钮。" },
  { key: "settings", title: "20 / 设置", page: "settings", steps: [["tab", "3"], ["settings"]], ready: ".ac-setting-scene", note: "设置行、分组与开关默认状态。" },
];
const renderer = document.querySelector("#renderer");
const status = document.querySelector("#status");
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));
async function until(test, label, timeout = 18000) {
  const start = performance.now();
  while (!test()) {
    if (performance.now() - start > timeout) throw new Error("等待超时：" + label);
    await sleep(80);
  }
}
const visible = element => !!element && element.getClientRects().length > 0 &&
  getComputedStyle(element).visibility !== "hidden";
async function click(doc, selector) {
  await until(() => [...doc.querySelectorAll(selector)].some(visible), selector);
  [...doc.querySelectorAll(selector)].find(visible).click();
  await sleep(280);
}
function activeCss(doc) {
  const visit = rules => [...rules].map(rule => {
    if (rule.type === CSSRule.MEDIA_RULE)
      return doc.defaultView.matchMedia(rule.conditionText).matches ? visit(rule.cssRules) : "";
    if (rule.type === CSSRule.SUPPORTS_RULE)
      return CSS.supports(rule.conditionText) ? visit(rule.cssRules) : "";
    return rule.cssText;
  }).join("\n");
  return [...doc.styleSheets].map(sheet => visit(sheet.cssRules)).join("\n");
}
function copyState(doc, clone, original) {
  const src = [original, ...original.querySelectorAll("*")];
  const dst = [clone, ...clone.querySelectorAll("*")];
  for (let index = 0; index < src.length; index++) {
    const a = src[index], b = dst[index], style = doc.defaultView.getComputedStyle(a);
    // Freeze viewport-relative dimensions and current focus state at the source viewport.
    for (const key of ["width", "height", "min-width", "min-height", "max-width", "max-height",
      "font-family", "font-size", "line-height", "font-weight", "letter-spacing", "color",
      "background-color", "border-color", "border-width", "border-radius", "box-shadow",
      "outline", "outline-offset", "transform", "opacity", "visibility", "display"]) {
      b.style.setProperty(key, style.getPropertyValue(key));
    }
    b.style.setProperty("animation", "none", "important");
    b.style.setProperty("transition", "none", "important");
    if ("value" in a && a.tagName !== "LI") {
      b.value = a.value;
      b.setAttribute("value", a.value);
      if (a.tagName === "TEXTAREA") b.textContent = a.value;
    }
    if ("checked" in a) b.checked = a.checked;
    if (a.tagName === "SCRIPT") b.remove();
    b.removeAttribute("inert");
    if (a.scrollTop || a.scrollLeft) b.dataset.exportScroll = `${a.scrollLeft},${a.scrollTop}`;
  }
}
async function report(record) {
  await fetch("/report", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(record) });
}
async function run() {
  const results = [];
  for (const [index, state] of states.entries()) {
    status.textContent = `准备 ${index + 1}/${states.length}：${state.title}`;
    try {
      renderer.src = `/app?export=${state.key}${state.hash || ""}`;
      await new Promise((resolve, reject) => {
        renderer.onload = resolve;
        renderer.onerror = reject;
      });
      const doc = renderer.contentDocument;
      await doc.fonts.ready;
      await until(() => !doc.querySelector(".planet-loader") && !doc.querySelector(".app")?.inert, "初始界面");
      for (const [action, id] of state.steps)
        await click(doc, `[data-act="${action}"]${id === undefined ? "" : `[data-id="${id}"]`}`);
      for (const selector of state.selectors || []) await click(doc, selector);
      if (state.input) {
        const input = doc.querySelector(state.input[0]);
        input.value = state.input[1];
        input.dispatchEvent(new renderer.contentWindow.Event("input", { bubbles: true }));
      }
      if (state.submit) doc.querySelector(state.submit).requestSubmit();
      await until(() => doc.querySelector("#jz-pocket-062")?.dataset.page === state.page &&
        [...doc.querySelectorAll(state.ready)].some(visible) &&
        !doc.querySelector(".planet-loader") && !doc.querySelector(".app")?.inert, state.key);
      if (state.focus) doc.querySelector(state.focus).focus();
      await doc.fonts.ready;
      await until(() => [...doc.images].filter(visible).every(img => img.complete && img.naturalWidth > 0), "图片");
      await sleep(600);
      const article = document.createElement("article");
      const title = document.createElement("h2");
      title.textContent = state.title;
      const note = document.createElement("p");
      note.textContent = state.note;
      const host = document.createElement("div");
      host.className = "screen";
      host.setAttribute("aria-label", state.title);
      const shadow = host.attachShadow({ mode: "open" });
      const css = document.createElement("style");
      css.textContent = activeCss(doc) + "\n:host {display:block;width:393px;height:852px;} #jz-pocket-062 {width:393px!important;height:852px!important;min-height:0!important;} * {animation:none!important;transition:none!important;}";
      shadow.append(css);
      const original = doc.querySelector("#jz-pocket-062");
      const clone = original.cloneNode(true);
      copyState(doc, clone, original);
      shadow.append(clone);
      article.append(title, note, host);
      document.querySelector("#screens").append(article);
      for (const item of shadow.querySelectorAll("[data-export-scroll]")) {
        const [left, top] = item.dataset.exportScroll.split(",").map(Number);
        item.scrollTo(left, top);
      }
      // Top-layer dialogs lose their native backdrop when cloned. Preserve that visual explicitly.
      for (const dialog of doc.querySelectorAll("dialog[open]")) {
        const target = shadow.getElementById(dialog.id);
        if (!target) continue;
        const rect = dialog.getBoundingClientRect();
        Object.assign(target.style, { position: "absolute", left: rect.left + "px", top: rect.top + "px", margin: "0", zIndex: "10001" });
        const backdrop = document.createElement("div");
        const style = doc.defaultView.getComputedStyle(dialog, "::backdrop");
        Object.assign(backdrop.style, { position: "absolute", inset: "0", background: style.backgroundColor, backdropFilter: style.backdropFilter, zIndex: "10000" });
        clone.append(backdrop);
      }
      if (index === 0) {
        const fonts = document.createElement("style");
        fonts.textContent = [...doc.styleSheets].flatMap(sheet => [...sheet.cssRules])
          .filter(rule => rule.type === CSSRule.FONT_FACE_RULE).map(rule => rule.cssText).join("\n");
        document.head.append(fonts);
      }
      const result = {
        key: state.key, title: state.title, ok: true, page: original.dataset.page,
        textElements: [...clone.querySelectorAll("*")].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).length,
        svg: clone.querySelectorAll("svg").length, images: clone.querySelectorAll("img").length,
        focus: state.focus ? doc.activeElement?.getAttribute("name") : null,
        dialogs: [...doc.querySelectorAll("dialog[open]")].map(d => d.id),
      };
      results.push(result);
      await report(result);
    } catch (error) {
      const result = { key: state.key, ok: false, error: String(error) };
      results.push(result);
      await report(result);
    }
  }
  renderer.remove();
  await document.fonts.ready;
  window.exportResults = results;
  document.body.dataset.exportReady = String(results.every(result => result.ok));
  status.textContent = `准备完成：${results.filter(result => result.ok).length}/${states.length}`;
  if (results.some(result => !result.ok)) return;
  // Load the official capture only after every real application state is ready.
  const script = document.createElement("script");
  script.src = "https://mcp.figma.com/mcp/html-to-design/capture.js";
  script.async = true;
  document.head.append(script);
}
run().catch(error => { status.textContent = "导入准备失败：" + String(error); report({ fatal: String(error) }); });
