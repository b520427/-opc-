# 真实 UI 采集记录

采集日期：2026-11-29（Asia/Shanghai）。来源：`http://127.0.0.1:8792/app`。Chromium 隔离新会话，手机视口 390×844，device scale factor 1，所有截图实际尺寸均为 390×844 PNG。未修改应用源码或运行服务。

HTTP HTML 响应 SHA-256：`89fde3751419c33b235006d6cc153a13d8c977fefc85e1ace8b6c72944e6baeb`，与 `ui/checkpoints/dock-reference-20261129/CHECKPOINT.md` 最终发布版本一致。

| 文件 | 实际入口与截图状态 | 限定说明 |
| --- | --- | --- |
| `ui-current-home-390.png` | 首页初始推荐，公告、讨论、作品双列、中央发布按钮 | 页面内试用人数为本地示例数据 |
| `ui-current-discover-390.png` | 底栏「广场」，类型与排序、搜索入口 | 页面明确写有「示例试用数据」 |
| `ui-search-focused-390.png` | 广场可见搜索入口，输入「石迹手记」并聚焦 | 未提交搜索；真实单层输入及清空、搜索按钮 |
| `ui-work-detail-field-390.png` | 广场打开「石迹手记」作品详情 | v1.2，本地示例作品 |
| `ui-feedback-field-390.png` | 作品详情的「提交反馈」，展示版本、输入/实际/预期字段 | 实际结果填入演示文字，未点击「保存版本反馈」 |
| `ui-community-linked-work-390.png` | 底栏「论坛」打开第一篇帖子详情 | 帖子引用「社团印刷室」，可见作品关联卡、回复、私信图标 |
| `ui-mentor-candidates-empty-390.png` | 底栏「我的」进入「导师候选夹」 | 路由可用，隔离新会话为空，未添加候选或制造指导记录 |
| `ui-publish-focused-390.png` | 中央发布入口选择「发布作品」，填写作品名称与一句话介绍 | 等待本地草稿自动保存后采集，未发布；标签/必填/类型/学院可见 |
| `ui-private-inbox-390.png` | 首页私信入口 | 两条示例会话，无发送操作 |

底栏/私信图标近景可直接在 PPT 中原生裁切 `ui-current-home-390.png`（完整底栏和顶部信封）或 `ui-community-linked-work-390.png`（文章操作私信）。没有新画或重制截图图标。

导师项目卡：代码中存在受候选记录和作者授权约束的项目卡流程，但本轮新会话没有合格候选，因此未采集项目卡，也未伪造数据。导师页在 PPT 应称「导师候选夹原型入口/空态」，不能称已有指导成果。

安全与真实性：隔离浏览器拦截所有非 GET/HEAD 网络请求，并捕获取消所有表单 submit。页面导航均点击真实可见按钮。演示表单可自动存入这个隔离浏览器的本地草稿；关闭上下文后即结束，没有用户真实浏览器数据变动。页面计数、评分、用户、作品均为原型示例，不能作为平台运营数据。

复现脚本：`E:\opc项目\output\presentations\20261129-opc\build\capture_ui.py`。

## 第 11 页控件细节补充

同日从同一服务版本，以 deviceScaleFactor=2 直接使用 Playwright 原生局部截图。三张均已亲看，不经拼画、重绘或图像放大。

| 文件 | CSS 截取范围 | 实际 PNG 像素 | 状态 |
| --- | --- | --- | --- |
| `ui-detail-searchbar.png` | 390×86 | 780×172 | 返回、聚焦搜索框、清除与搜索整行；填入石迹手记，未搜索提交 |
| `ui-detail-dock.png` | 390×97 | 780×194 | 首页底栏完整实际外框，含浅隆起、中央发布按钮、四个图标与原底部留白 |
| `ui-detail-publish-fields.png` | 约 359×327 | 718×652 | 保存状态、填写说明、基本信息、作品名称与一句话介绍、必填标记与真实输入焦点 |

精确 clip 及来源 SHA-256 已保存 `detail-capture-metadata.json`。复现命令：`python build/capture_ui.py --details`（工作目录为本次 PPT 输出根目录）。仍使用隔离浏览器并拦截所有 submit 与非 GET/HEAD 网络请求，没有点击发布或保存反馈。
