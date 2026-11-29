# 导航、筛选与消息语义 · 实施检查点

日期：2026-11-28。分组：UX-03/04/05/09，并接入搜索新页面契约。主审统一构建与交付，本代理只构建隔离预览，不更新根目录或运行中 `/app` 产物。

## 已落代码

- `ui/src/planet.js`：增加独立 `homeFilters` 与 `homeCollection()`；首页筛选不再跳广场，不影响广场过滤；当前条件/数量反馈；跨首页推荐/最新/排行保留条件；讨论卡片 `home-discussion` 明确帖子 id；首页私信使用信封图标。
- `ui/src/events.js`：首页讨论直达对应帖子，公告论坛入口显式切 community；首页清筛选动作；栏目局部更新后同步 history；作品发布/编辑成功删除草稿后调用 `flushCreationDrafts()` 防持久化残留；初始化调用 `prepareBrowserNavigation()`。
- `ui/src/views.js`：`search-results` 独立渲染状态；搜索 routeKey 纳入 `searchId`；真实页面 history snapshot，页面进入 push、参数改变 replace，popstate 恢复目标状态、排序/筛选/论坛子区、滚动、草稿与焦点；App 返回优先走已知父历史；弹层后退只关闭弹层；脏资料经 `navigateBrowser(action)` 接入现有 guard；`backWithRouteUpdate(patch,after)` 用于结果编辑返回输入页时保留新筛选。
- `planet-work-links.js` 本轮未修改；通过现有深链解析与新历史初始化对接。

## 跨代理整合契约

- 主审 `search.js`：input/results route 各有唯一 `searchId`；编辑结果调用 `backWithRouteUpdate({draft,college,type,task},focusSearchInput)`。
- 主审 `controls.js`：`filtersInUse` 和 openFilters 识别 `search-results` 与首页独立过滤。
- 主审 `planet-reading.js`：首页最新/排行用 `homeCollection()`。
- 主审 `planet-account.js`：`navigateBrowser = action => guard(() => previousBrowserNavigation(action))`，沿用原 dirty/save/keep/discard 行为。
- 创作代理 `studio.js`：提供 `flushCreationDrafts()`。

## 运行证据

独立构建目录：`ui/previews/ux-flow-20261128/navigation-build/`。测试为新建临时 Chrome context，390×844、reduced_motion=reduce，非 GET/HEAD 请求被拦截。没有发布、发送、修改用户现有存储或操作右侧浏览器。

命令：

```powershell
& 'C:/Program Files/AutoClaw/resources/python/python.exe' -c "import sys;sys.path.insert(0,'E:/opc项目/ui/tools');from build import build;build('E:/opc项目/ui/previews/ux-flow-20261128/navigation-build')"
& 'C:/Program Files/AutoClaw/resources/python/python.exe' 'E:/opc项目/ui/tools/verify_ux_navigation_20261128.py'
```

最终脚本退出码 0；20 项检查，0 pageerror：

1. 首页最新筛选艺术学院仍在首页、两件匹配、条件数量可见。
2. 首页切排行后过滤与条件提示保留。
3. 论坛先看私信，首页讨论仍直达正确帖子。
4. 第三条公告真实可见按钮直达 community。
5–9. 详情→评价，浏览器后退/前进、App 返回后前进都恢复正确页面。
10–13. 搜索输入→结果→详情→返回结果→返回输入→返回广场；编辑关键词保留。
14–15. 资料脏内容浏览器后退，继续编辑/放弃更改均按原保护工作。
16. 分享弹层打开时浏览器后退只关弹层，停留详情。
17. 未提交评价内容后退再前进仍保留草稿。
18. 结果滚动约 420px，详情返回恢复原位置。
19. 搜索结果筛艺术学院→修改搜索→再次提交，条件仍在且两件作品。
20. 独立 loopback HTTP 直达 `#work=image-studio`，App Back 到广场、浏览器 Forward 恢复详情。

JSON 和截图：`ui/previews/ux-flow-20261128/navigation/observations.json`、同目录 PNG。第20项在 JSON 中记录，没有另行截图。

## 失败与恢复记录

- 初轮独立构建在主审新 CSS 文件尚未落盘时失败；文件到位后构建通过。
- 初轮测试有 Playwright `wait_for_function` 参数写法错误，已修正为 `arg=`。
- 公告按钮初测误选未激活轮播页，点击被容器拦截；改成切换第三条公告后点真实激活按钮，最终通过。
- 未将失败尝试算作产品验收通过。

## 限制

这不是所有原生设备和弹层组合的全量测试。真实手机键盘、Android硬件返回、全部媒体子弹层及跨刷新浏览器任务恢复仍需专项验收；本轮证明页面级浏览器 Forward/Back、深链父页与常用分享弹层路径。独立测试产物不能代替主审对最终服务构建的验收。
