# 底栏重构前的源码快照

本目录保留改动前的 `motion.js`，以及旧底栏引用的图标、事件、布局和收起样式。重构开始时，`ui/src/planet-dock.css` 和 `ui/src/planet-dock.js` 均不存在。

新底栏使用原有五格滑块、路由和返回焦点机制。在 `motion.js` 的 `position` 绘制回调中，`--dock-position` 把同一连续位置传给配色和图标填充。构建时将 `planet-dock` 放在 `events.js` 之前，且放在原样式之后。

验收脚本、438×533 前后首屏、四种选中态、半程拖动帧及浏览器测量保存在 `ui/previews/planet-polish-r5/dock/`。在项目根目录运行 `python ui/previews/planet-polish-r5/dock/verify.py --preview 文件路径或本地URL` 可重新检查构建产物。
