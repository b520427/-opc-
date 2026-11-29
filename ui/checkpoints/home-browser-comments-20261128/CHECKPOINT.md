# 首页浏览器批注调整

日期：2026-11-28。

## 已完成

- 删除首页 `.planet-header` 中的搜索入口。
- 保留通知按钮，并通过 `justify-content:flex-end` 让按钮继续靠右。
- 将“正在热议”从推荐作品列表底部移到吉祥物横幅后、首页分类栏前。
- 从 `planetHomeContent()` 移除重复的讨论卡输出；推荐、最新、排行切换时保留同一张讨论卡。
- 保留作品广场的搜索入口及共享搜索样式。
- 三处既有验收流程改为先进入作品广场再打开搜索，适配首页入口的删除。

## 修改与构建

- 页面源码：`ui/src/planet.js`、`ui/src/planet-shell.css`。
- 说明注释：`ui/src/planet-interaction.js`。
- 既有验收入口：`ui/tools/verify_planet.py`、`ui/tools/verify_planet_reading.py`、`ui/tools/package_planet_web.py`。
- 已重新构建根目录的两份 HTML 预览，以及 `ui/design/20261126-figma-current-ui/build/` 中的两份 HTML 预览。
- 右侧浏览器地址：`http://127.0.0.1:8792/app`。
- 已刷新右侧浏览器，核对产品文档标题、首页内容和搜索入口的移除。
- 本次实际响应 HTML SHA-256：`84c21c39fd2b8d095080e4c6bd02c6f365f7495a13ee1484bfc52505d92b7e2f`。

## 已执行的验收

使用 Chrome 和 Playwright 对实际服务页面执行定向验证，结果通过：

- 473×685、390×844、320×568 下均无横向溢出。
- 首页搜索按钮数量为 0，讨论卡数量为 1。
- 页面顺序为：通知栏 → 吉祥物横幅 → 正在热议 → 分类栏 → 作品内容。
- 推荐、最新、排行连续切换后，讨论卡位置不变且仍为同一 DOM 节点。
- 通知按钮与横幅右边缘对齐。
- “去看看”进入论坛，通知进入私信，首页筛选可打开并取消。
- 横幅按钮进入作品广场；广场搜索“校园智能助手”返回对应作品。
- 页面脚本错误数量为 0。

验收截图：

- `ui/previews/home-browser-comments-20261128/home-after-473x685.png`
- `ui/previews/home-browser-comments-20261128/home-after-390x844.png`
- `ui/previews/home-browser-comments-20261128/home-after-320x568.png`

本轮只执行上述定向验收，未运行全部项目验收套件。

## 恢复依据

本目录保存了修改前的首页构建、两份根目录预览，以及相关源码和验收脚本的 `before` 副本。后续继续修改时以当前源码和右侧预览为基线。
