# R7 底栏间距

`planet-scrollnav.js` 是更改观察方式之前的完整备份。此次脚本变更只在观察 `.dockarea` 时指定 `border-box`，让安全区内边距变化也触发总高度更新。R7 的视觉改动集中在新增的 `ui/src/planet-insets-r7.css`。

对应的参考素材像素测量、浏览器截图、验证脚本与结果位于 `ui/previews/planet-polish-r7/insets/`。R6 基线页面 SHA-256 为 `d05d77e8758488f0c5dc2b3b0b9731c545b7f1f91ffaead9bc24b73eba58bc62`。正式 R7 构建的摘要随每组验证结果保存在 `insets.json`。
