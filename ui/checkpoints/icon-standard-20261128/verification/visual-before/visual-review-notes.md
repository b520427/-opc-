# 当前真实页面视觉审查 — 2026-11-28

检查对象为 `http://127.0.0.1:8792/app`，使用独立 Chrome Playwright context，不连接用户浏览器、不清空用户存储，不提交表单。页面内容 SHA-256 为 `a041313d6aa39314d42fee511465e099e438b8aa41f56370d0423d6ccea3c31e`。

已完整读取 ai-icon-generation 和 frontend-design Skill，按真实小尺寸图标的辨识度、系列线宽与界面层级检查。本轮不生图、不修改 src/build/live。

## 截图与观测

每个界面都同时截图 390×844 和 320×844，共 22 张 PNG：

- `home-{width}.png`、`home-content-{width}.png`
- `plaza-{width}.png`
- `search-{width}.png`、`search-results-{width}.png`
- `forum-{width}.png`、`messages-{width}.png`
- `mine-{width}.png`
- `compose-menu-{width}.png`
- `publish-{width}.png`、`publish-content-{width}.png`

`visual-observations.json` 记录入口、主内容区宽度、标题、输入控件和可见区域按钮/SVG 的尺寸。22 个截图状态的主内容区横向溢出均为 0px，浏览器 pageerror 为 0。该结果证明此次截图状态，不等于穷举交互验收。

## 按优先级排序的可实施问题

### 1. 发布表单的标签和选择器缺少统一层级

证据：`publish-390.png`。普通文本字段用左标签加右侧低权重“必填”；类型/学院却显示同重的“类型 必填”“学院 必填”。选择器又是高亮蓝边圆角，与普通输入的中性边框不一套。

选择器：`.com-publish .choice-head`、`.com-publish .creation-field-label`、`.com-publish .filterrow`、`.com-publish input[name="title"]`、`.com-publish input[name="short"]`。

规格：所有字段主标签 14px/600；必填提示 12px/400、`#52647a`，与主标签明确分开；选择器闭合高度 46–48px、圆角 12px、边框 `#d8e1ec`，值 14px/400，展开箭头 16px；焦点态才使用蓝色强调。作品名称和一句话介绍可增加真实示例占位文字，帮助首屏空表单形成内容节奏。

### 2. 分类轨道在小屏完全吞掉最后一个分类

证据：`plaza-320.png` 仅显示到 Skill，安卓应用整项不露；`search-results-390.png` 最后一项被裁切。当前轨道在窄屏没有足够明确的延续提示。

选择器：`.planet-directory .dir-types`、`.planet-directory .dir-pill`、`.ux-search-results .plaza-categories`、`.ux-search-results .category-pill`。

规格：保留横向单行与 44px 点击区；右端稳定保留 18–24px 渐隐或半项可见空间，让横向内容的延续能被识别；分类 gap 为 10–12px；点击所选项后使该项完整滚入视区。不要增加一整行分类或让分类与排序同重。

### 3. 论坛顶部的图标和写作按钮视觉重量落差大

证据：`forum-390.png`、`messages-390.png`。tab 图标实测 16×16px，使用 24 格 SVG、1.7 stroke，实际笔画约 1.13px，配旁边 16px 文字显得细碎；右侧 44px 实蓝圆写作按钮则抢过整个 tab 组。

选择器：`.com-forum-toolbar .forum-tabs .jz-ic`、`.com-forum-toolbar .forum-tabs .tab`、`.com-forum-toolbar .com-forum-compose`。

规格：顶部功能图标统一 18px、SVG stroke 1.8、圆角端点；tab 文字 15px/600；写作按钮保持 44×44px 热区、图形 18px，采用浅蓝背景加深蓝线形图标，降低相对 tab 的重量。论坛底栏继续使用气泡图标，不改成信封；底栏的首页/广场/发布/论坛/我的栏目不变。

### 4. 私信页的大片蓝紫渐变弱化任务布局

证据：`messages-390.png`。顶部两行会话仅占 y=64–232px，之后直到底栏都是首页式蓝紫渐变，视觉上像容器未铺满。会话本身已有清楚的头像、未读红点和摘要，无需再加运营插画。

选择器：`.com-forum[data-section="messages"]`、`.com-forum[data-section="messages"] .ac-conversations`、对应论坛 main 背景。

规格：私信区域使用统一任务背景 `#f6f8fb`，会话列表保留白底 12px 圆角；列表仍为 84px 最小行高、48px 头像、14px 摘要；保留红点，避免仅靠选中颜色表达未读状态。不要为填空强行加 IP 或装饰。

### 5. 我的页空状态的粗文件夹和重阴影 CTA 脱离同页控件语言

证据：`mine-390.png`。快捷入口是规整 21px 蓝色线图标配浅蓝底；下方空内容区使用灰色文件夹和大蓝色阴影胶囊按钮，圆角与重量均不同。

选择器：`.com-mine .profile-shelf .empty`、`.com-mine .profile-shelf .empty > svg`、`.com-mine .profile-shelf .empty .primary`。

规格：空态文件夹使用 28–32px、1.8 stroke、`#627b99`；CTA 最小 44px 高、圆角 12px、纯蓝色、无重阴影，文字 15px/600；空态块上下 padding 24px。保留“还没有发布作品”和“发布第一件作品”的明确动作关系。

## 必须保留

- 首页无搜索框。
- 首页顺序为公告 → 讨论 → 作品。
- 不新增上周精选。
- 底栏既定栏目保留，论坛保持气泡语义。
- 搜索保留同行返回、输入和搜索动作；不加头部 IP。

## 执行记录

截图脚本为 `capture_visual_review.py`。首次在搜索结果页尝试切底栏超时；第二次误以为返回一步可直达广场而超时。两次均未修改业务状态；最终通过重新载入入口后继续访问所有界面，已成功完成两种宽度的 22 张截图，最终运行退出码 0。
