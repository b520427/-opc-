# R6 底部导航交接（2026-11-23）

正式构建 SHA-256：`d05d77e8758488f0c5dc2b3b0b9731c545b7f1f91ffaead9bc24b73eba58bc62`。

`planet-dock.css`、`planet-dock.js`、`motion.js` 是 R6 修改前的源码副本；对应现用文件在 `ui/src/`。`previous-regression.zip` 保存本次运行前的相关报告和截图（压缩包内从 `ui/previews/` 起算）。

底栏占 65 CSS 像素（另外尊重设备底部安全区），其中白色栏面为 48 像素。圆形发布按钮直径 50 像素，16 像素伸出栏面，露出部分可点，正文在占位上方结束。文字不参加动画；图标在 305 毫秒内压缩并回弹，减弱动态效果时禁用。同一时刻至多一个图标在运动。

`ui/previews/planet-polish-r6/dock/dock.json` 记录从正式预览 URL 收到的页面字节摘要、4 种视口、34 项输入场景、真实帧中的图标形变与标签位置。触感计数使用浏览器内的宿主替身，仅核验网页发起的请求次数，不证明物理马达振动。`icon-bounce.webp` 来自 Chrome 实际合成帧；`icon-bounce.json` 给出四次触摸的逐次统计和文件摘要。

从项目根目录复验：

```powershell
$sha = 'd05d77e8758488f0c5dc2b3b0b9731c545b7f1f91ffaead9bc24b73eba58bc62'
$url = 'http://127.0.0.1:8791/'
python ui/previews/planet-polish-r6/dock/verify.py --preview $url --sha256 $sha
python ui/previews/planet-polish-r6/dock/record_motion.py --preview $url --sha256 $sha --output ui/previews/planet-polish-r6/dock
python ui/tools/verify_planet_release.py navigation scrollnav loader spacing interaction community timeline
```

七组既有回归均已通过；报告在 `ui/previews/planet-release/regression/` 对应的七份 JSON。独立候选页哈希 `1423c95f…a392` 仅用于前期测试，不用作正式交付证明。
