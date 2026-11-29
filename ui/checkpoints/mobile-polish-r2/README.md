# 手机版 UI 第二轮 · 恢复点

目录中的旧 HTML 是 532daea0… 基线；旧 APK 和对应报告在 `android-before/`。本轮三个问题的修改前画面在 `ui/previews/planet-spacing/before/` 和 `ui/previews/planet-forum-timeline/before/`。`planet.pre-switch.js` 是完成避让排版后、优化栏目切换前的中间快照。

发布候选 `934398e95fe9356d27c07c874ce392430ecf03418b0c1a8939f584f8aa7a910d`，含首页按栏目局部更新及紧凑论坛短滚动修正。`isolated-scroll.json` 对应临时验证页面；交付使用 `ui/previews/planet-interaction/scrollnav.json`。

要核对发布，先看 `ui/previews/planet-release/regression/*.json` 的状态和 HTML 哈希，再看 `ui/previews/planet-release/delivery.json` 是否指向同一构建。复验命令和上线边界见根目录《灵感星球-前端交付与验收》。
