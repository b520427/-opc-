# App UX 改版 · 实施与交付检查点

日期：2026-11-28。状态：本轮代码已实施，根目录与实际 `/app` 服务产物已同步，定向回归通过。

## 当前运行版本

- 地址：`http://127.0.0.1:8792/app`。
- HTTP 实际读取：2,899,065 bytes。
- 最终 SHA256：`A041313D6AA39314D42FEE511465E099E438B8AA41F56370D0423D6CCEA3C31E`。
- 根目录 `灵感星球-首页预览.html`、`见作-手机交互预览.html`、服务 `ui/design/20261126-figma-current-ui/build/` 下同名文件，以及 integration 验收包均由同一源码生成。
- 从 HTTP 读取的响应体哈希与根目录和服务磁盘文件相同，不是只凭文件时间认定部署。
- 原有 loopback 服务仍运行，无需重启。没有自动控制或刷新用户右侧现有浏览器；用户刷新即可加载新版。未清理用户持久数据。

## 已实施

1. **搜索（UX-01/02）**：搜索输入与 `search-results` 形成真实返回层级；提交结束编辑，结果页关键词栏点按回编辑；相关/最新/人气排序、类别、条件反馈和清除；完整作品卡片展示名称、介绍、作者、类型、真实试用数据；稀疏和零结果不伪造内容；详情返回保留查询、排序、筛选、焦点与滚动。
2. **目的地/筛选/历史（UX-03/04/05）**：首页讨论直达当前帖子并返回来源；论坛公告显式进入社区；首页独立筛选，不跳广场，不丢最新/排行；参数变化替换历史、页面进入新建历史；前进/后退恢复任务，分享层先关闭、资料编辑保留离开确认。
3. **创作与内容归档（UX-06/07/08）**：作品文本与封面草稿防抖持久化、刷新恢复、保存失败状态及未保存离开保护；我的内容新增作品/文章/草稿，浏览记录分组；草稿继续/取消删除/确认删除，失败保留；发布字段分组，统一必填/选填，补充信息可展开；发布/编辑成功后清除持久草稿。
4. **图标语义（UX-09）**：首页、广场、桌面私信入口和论坛私信动作统一信封语义，不再用铃铛或发送箭头表示私信目的地。
5. **详情/任务页/控件（UX-10/11）**：移除覆盖作品封面的平台吉祥物；收藏/赞同轻量行、低频操作归更多；目录压为一行页内定位；设置/评价/体验等任务页统一安静表面与返回栏；搜索与广场分类由多层胶囊改为轻量标签与明确选中线；输入、标题、正文、触摸区按组件规范收束，沿用已有完整中文字体。

首页已有决定均保留：顶部推荐/最新/排行/筛选、无首页搜索、公告→讨论→作品顺序、无上周精选。UX-12 是审查中明确的可选建议，没有为追求首屏内容量擅自删除或折叠公告/讨论；首页应用筛选后会定位到结果。

本轮依照 frontend-design、ui-ux-pro-max 把品牌表达集中在发现与有意义的空状态，功能页以任务为主。没有新生图、没有向 Figma 写入；现有吉祥物及作品封面继续使用，不用新增素材替代交互修复。

## 实际验证

### 最终实际服务 `/app`

- `ui/tools/verify_ux_search_20261128.py --url http://127.0.0.1:8792/app`：6组检查通过，IME、回车/按钮提交一致、输入/结果分离、多层返回、排序与焦点、空结果重试；320/390/473/1018 视口无 main 横溢。大视口沿用现有480px App壳，不把它声称为新桌面版。
- `ui/tools/verify_ux_navigation_20261128.py --url http://127.0.0.1:8792/app`：20个定向检查通过，包含首页就地筛选、社区/帖子目的地、前进/后退、profile离开保护、弹层、评价草稿、结果滚动420px恢复、筛选返回编辑、HTTP直达作品深链。第20项深链使用最终同字节integration包的临时HTTP服务。
- `ui/tools/verify_ux_creation_integrated.py --url http://127.0.0.1:8792/app`：5组通过，作品文本/URL/封面刷新恢复、隔离本机发布与编辑成功后旧草稿不复活、文章草稿刷新/恢复/删除、存储失败状态及卸载保护。所有创建仅在临时context本机存储；非读取网络请求为0，没有发布到远端或用户浏览器。
- `ui/tools/verify_home_announcements.py`：7组通过，实际6秒轮播计时、暂停持久、focus/hover/offscreen/reduced-motion、路由卸载、真实CDP触摸滑动及立即CTA点击；未恢复首页搜索或上周精选。
- 上述运行均零 pageerror。

### 最终同字节集成包

- `ui/tools/review_ux_integration_readonly_20261128.py`：12个320/390任务视图无 main 横溢，评价标题与44×44返回区正常；普通iframe、sandbox iframe、跨端口嵌入实际8792/app均可显示并进入搜索，零pageerror；记录哈希为最终 `A041313D…`。
- 所有本轮修改JS通过 `node --check`；独立详情验收另覆盖320/390/473/1018的更多、页内定位、收藏/点赞、分享、评价与设置。

公告测试起初沿用“讨论返回论坛”的旧断言而失败；新入口直达帖子且返回来源首页，修正测试期望后全程重跑通过。两组补验代理因上游连接中断退出，主审接手联合创作测试，最终只读复核由导航代理及主审完成；没有将中断任务当成通过。

## 源码与规范

修改：`controls.js`、`events.js`、`planet-account.js`、`planet-community.js/css`、`planet-directory.js`、`planet-reading.js`、`planet.js`、`search.js`、`showcase.js`、`social.js`、`studio.js`、`views.js`。

新增：`ui/src/ux-detail.js`、`ux-detail.css`、`ux-search.css`；构建脚本 `ui/tools/build.py` 接入模块。

- 设计规范：`E:/opc项目/design-system/MASTER.md`。
- 审查基线：`ui/design/20261128-ux-audit/UX-REVIEW.md`。
- 专项实施记录：本目录 `CREATION-CHECKPOINT.md`、`NAVIGATION-CHECKPOINT.md`。
- 独立复核初版：本目录 `FINAL-READONLY-REVIEW.md`（早期哈希；以最终运行JSON和本检查点为准）。

## 验收产物

- `ui/previews/ux-flow-20261128/search/verification.json` 及各宽截图。
- `ui/previews/ux-flow-20261128/navigation/observations.json` 及20项记录。
- `ui/previews/ux-flow-20261128/creation-integrated/results.json` 与发布/文章草稿截图。
- `ui/previews/ux-flow-20261128/final-readonly/observations.json` 与12视图/3种iframe截图。
- `ui/previews/home-announcement-carousel-20261128/interaction-report.json`。

## 恢复与后续边界

项目无Git，开始前全量源码备份为 `before/src/`，构建脚本为 `before/build.py`；更新前根目录/服务HTML在 `before-html/root.html`、`served.html`。恢复时只应用相关差异并重新构建，不整目录覆盖后续用户修改。未删除用户内容。

尚未宣称验收：真实手机软键盘/硬件返回、Android进程回收与原生存储桥、长列表性能/弱网、全部媒体弹层组合、屏幕阅读器、真实远端发布/发送。sandbox iframe的显示与导航通过不等于其受限origin下存储能力通过。本轮是已完成的定向改版，不是全设备/全业务状态的完整产品认证。
