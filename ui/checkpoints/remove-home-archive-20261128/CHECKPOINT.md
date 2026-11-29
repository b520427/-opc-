# 移除首页“上周精选” · 2026-11-28

## 已完成

- 删除 `ui/src/planet.js` 中的 `planetPreviousPicks()` 和推荐栏目中的调用，首页不再渲染 `.planet-archive`。
- 保留四张推荐作品、公告轮播、校园讨论、顶部栏目与底部导航；未删除作品目录或共用精选切换逻辑。
- 更新 `ui/tools/verify_planet.py`，以最终推荐作品的详情／返回／底部可见性检查替换旧模块验收。
- 在 `ui/tools/verify_home_announcements.py` 加入首页及栏目切换后 `.planet-archive` 数量为 0 的回归断言。
- 已重新生成根目录与实际 `/app` 服务 build 目录的预览 HTML。

## 实际验收

- 访问 `http://127.0.0.1:8792/app`，检查 1018×685、473×685、390×844、320×568。
- 各尺寸在推荐／最新／排行间切换后，无 `.planet-archive`、无“上周精选”文本；推荐作品保持四张，公告与讨论各一份。
- 列表底部只有原有约 37–38px 的安全间距，无模块占位、横向滚动或作品被导航遮挡。
- 最后一件推荐作品可打开正确详情并返回首页；零 pageerror。
- 已刷新用户右侧现有浏览器，读回文档标题“灵感星球 · 校园 AI 创作社区”、地址 `127.0.0.1:8792/app`，该文档内“上周精选”节点数为 0。
- 截图：`ui/previews/remove-home-archive-20261128/home-bottom-<width>x<height>.png`。

本轮运行的是上述定向检查，未运行整个旧版 `verify_planet.py` 或完整公告长周期测试；公告代码未改动。

## 构建与恢复

根目录与服务首页 SHA256 相同：

`050877AF59B9A74A9F698A4E365F8C70654B676862FF7486BFD62DB604D402FE`

本目录保留 `planet.before.js`、`verify_planet.before.py`、`verify_home_announcements.before.py`。如需恢复，请仅还原本次相关段落并重新构建，避免覆盖后续修改。
