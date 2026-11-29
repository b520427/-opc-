# R7 / 手机导航与排版

2026-11-23。`verified-r6/` 保留 R6 的两个单页、部署归档、安卓包、交付说明和最终审计。`tools/`、`glyphs/`、`type/` 保存变更前的相关源文件或过程材料。`candidate/` 是校对过程使用的本地构建，不作为交付入口。

正式交付使用根目录的 `灵感星球-首页预览.html` 和 `见作-手机交互预览.html`。本机 8791 返回相同字节。最终 HTML SHA-256 为 `edd236a58e1a8aa3679959f9e022e332c6f76f31735fd747df7327d04ff7a073`，静态 Web ZIP 为 `dbc16aa885a5cc85001e2b8fb0d336ef909d676ef00420e6623fe19f1fa647f1`。R6 哈希及文件仍保留在 `verified-r6/`。

调试签名 APK 为 `911f99d84c3846fa42cc7633639504a73e8ca8ff153674b1fed3a95adb2c9b39`。已完成 v2/v3 签名与设备安装字节回读；竖屏发布、试用和系统返回通过，专用模拟器已恢复原设置并关闭。[同版交付总检](../../previews/planet-release/delivery.json)包含 14 组回归与 50 份屏幕截图的校验。390px 宽的四处标签下均为 36 行，四个图标的标签位移均为 0。

**复查入口：** [离线图册](../../previews/planet-polish-r7/index.html)、[触摸录像](../../previews/planet-polish-r7/motion/glyph-motion.json)、[墨迹与下边缘实测](../../previews/planet-polish-r7/insets/insets.json)、[字体角色与不同输入字的实际渲染](../../previews/planet-polish-r7/type/results.json)。缩放参考时使用用户原图和录屏，不将画面里的留白归因于某台手机的系统手势区。动效通过实际浏览器触摸输入及合成画面确认，不能据此推断硬件马达强度。

**本次修正：** 中央发布和各栏目位置稳定；使用项目自己的可分层 SVG；新增按角色分发的本地字体，中文输入支持常用增补字及系统罕字回退；修复留白变更后收栏高度未更新、宋体标题触控区域挤压首行的问题。

**重跑：** 在项目根目录重新构建单页，从稳定的预览服务运行 `ui/tools/verify_planet_release.py` 全部组。专用 `motion/verify.py` 和 `insets/verify.py` 可以用 `--preview` 与 `--sha256` 锁住 8791 的正式内容。字体专项见 `type/verify.py`。[四个入口的逐帧图](../../previews/planet-polish-r7/motion/touch-glyph-keyframes.png)可从已核验录像用 `motion/print_frames.py` 重新取帧。安卓包构建和项目专用模拟器的两项验收独立进行，Web 检查和模拟器不能替代实体手机。部署包使用 `ui/tools/package_planet_web.py --verify`。最后按 `refresh_planet_screens.py`、`planet_iteration3_index.py`、`audit_planet_delivery.py`、`planet_release_index.py` 的顺序更新交付记录。
