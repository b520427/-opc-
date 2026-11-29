# 搜索框修订

本目录保存改动前的 `ui/src/planet-reading.js`、`ui/src/planet-reading.css` 和 `ui/src/search.js`。原文件名与源码目录一致。

在 438 × 533 的 Chrome 视口中，原输入框有一条直角蓝色描边，外侧胶囊另有焦点环。提交“石迹”得到 1 件作品，焦点落在 `BODY`。输入有内容时按 Escape 会返回首页。

当前实现给输入区统一的圆角焦点，16 像素字号，以及可用键盘访问的清空按钮。首轮独立构建已用 Chrome 的 IME 接口、实际键盘事件和筛选、详情返回操作通过回归。覆盖宽度为 320、360、390、438、480 像素。未测试物理输入法选词窗口。

统一构建完成后，在项目根目录运行 `python ui/tools/verify_planet_search.py`，会针对根目录的 `灵感星球-首页预览.html` 重新生成 `ui/previews/planet-search/search.json` 和截图。报告中的 `html_sha256` 标识实际测试的页面。
