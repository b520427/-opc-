# 首页顶部栏目与公告轮播 · 验收检查点

日期：2026-11-28（Asia/Shanghai）。

## 已交付

- 将推荐／最新／排行／筛选移入首页第一行，与通知按钮并排；上一轮删除的首页搜索框保持删除。
- 原吉祥物主视觉改为三张图文公告导览：探索作品、分享创作、校园论坛。复用 hero、pose-guide、pose-wave 已有素材，没有新增生图或虚构活动信息。
- 支持六秒自动轮播、分页点选、左右触摸滑动、分页键盘左右/Home/End，以及显式播放／暂停。
- 手动切页或点击公告入口后暂停；悬停、内容获得焦点、离开视口、页面不可见、弹窗覆盖时停止自动切换。减少动态效果默认暂停。
- 非活动公告同时设置 inert 和 aria-hidden。只有手动换页播报内容，不在自动播放时打断读屏。
- 讨论卡继续紧接公告。栏目切换仅替换 `.planet-home-results`，保持公告与讨论节点、焦点及播放状态。
- 触摸轻点在 touchend 先阻止兼容点击再激活按钮；排除大幅移动、多指、取消、移到其他目标及 disabled/inert 控件，避免滑动后首次轻点被浏览器吞掉或重复激活。

## 修改范围

- 新模块：`ui/src/planet-announcements.js`、`planet-announcements.css`。
- 集成：`ui/src/planet.js`、`planet-interaction.js`、`views.js`、`ui/tools/build.py`。
- 主回归：`ui/tools/verify_home_announcements.py`。
- 独立布局与触摸诊断脚本由只读审查代理添加，未修改产品代码。

## 已完成验收

1. 实际服务 `http://127.0.0.1:8792/app` 的 473×685、390×844、320×568 三种尺寸、每尺寸三张公告均已检查并截图。顶部五个操作均高 44px；无可见挤压／文字与插画重叠；窗口和主滚动区无横向滚动；零 pageerror。
2. 主交互回归 `verify_home_announcements.py` 全部 PASS：栏目切换与键盘操作、公告分页与 inactive 状态、三个 CTA、发布弹窗返回焦点、广场搜索、筛选、通知、讨论入口。
3. 实际等待完整六秒周期：主动开始播放且焦点不移开仍自动换页；暂停超过一个周期不换页；发布弹窗打开超过一个周期不换页，关闭后焦点返回原 CTA。
4. 焦点、悬停、离开视口、减少动态效果会停止轮播；离开首页超过六秒后旧节点没有更新。
5. 原生 Chromium 触摸滑动可换页，紧接着的首次 CTA 轻点可打开菜单。
6. 新建正常动态设置页面，默认播放正常，六秒后由第 1 张自动切到第 2 张，零 pageerror。
7. 已通过应用窗口的“重新加载页面”刷新用户右侧现有浏览器。读回地址为 `127.0.0.1:8792/app`；实际可见文档为“灵感星球 · 校园 AI 创作社区”，且存在“首页栏目”“校园公告与导览”“校园公告”和播放控件。
8. 独立触摸边界回归全部 PASS：CTA 垂直移动 65px、移出边界再返回起点均未误触；正常轻点及滑动后的首次轻点均只激活一次。等待 650ms 未出现重复点击，关闭菜单后焦点恢复，零 pageerror。

## 证据

- 交互报告：`ui/previews/home-announcement-carousel-20261128/interaction-report.json`（PASS，page_errors=[]）。
- 独立布局报告：同目录 `layout-review.json`。
- 最终触摸边界报告：同目录 `touch-boundaries-report.json`（PASS）；独立脚本为 `ui/tools/verify_announcement_touch_boundaries_review.py`。
- 截图：同目录 `layout-473-slide-1.png`、`layout-390-slide-1.png`、`layout-320-slide-1.png` 及各尺寸 slide-2/3；`touch-after-swipe.png`。
- 中间故障诊断：同目录 `touch-review.json`。此文件记录修复前故障，不能作为最终失败结论。

## 构建与备份

根目录两份预览、服务 build 目录两份预览均已同步，四份 SHA256 相同：

`F26D4EE95093BF8137C0912DC37634D6C9C5719D69246A46B30958BA2B751E3B`

本目录已保留修改前四份源码／构建配置，以及根目录与服务首页 HTML 快照；未覆盖上一轮 `home-browser-comments-20261128` 检查点。恢复时需结合后续用户改动有选择地还原，不直接覆盖整个目录。

## 范围边界

本轮只落实两项最新首页批注，不代表原长期项目所有页面已全面改版。公告内容仍为本机功能导览，未接后台公告系统；本轮没有执行 Figma 写入。右侧真实网页已更新，不另外生成对话内预览。
