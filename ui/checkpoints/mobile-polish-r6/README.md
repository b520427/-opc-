# 第六轮：底栏触摸反馈与首页作品流

运行中的本机页面、两份单页 HTML 和已安装 APK 内的 HTML 对应 SHA-256 `d05d77e8758488f0c5dc2b3b0b9731c545b7f1f91ffaead9bc24b73eba58bc62`。Web 部署包拆出共用资源，不能用部署包中 `index.html` 的字节直接比较离线单页。部署包及 APK 的 SHA-256 分别为 `ea89ebdda56721eaccb37f4b953cdda707110959be3f7e8e771bb6d98407344b`、`68384a47102efa5cc6bca891b917999008c5f2dc1b7db92b489567c62f93349b`。

- [正式验收页](../../previews/planet-polish-r6/index.html)：完整点击实录、图标逐次测量、首页作品截图、来源拆帧。
- [全量交付校验](../../previews/planet-release/delivery.json)：同版的 14 组 Web 回归、50 张截图和 7 类实际字体。另见[竖屏设备测试](../../previews/planet-release/android-portrait.json)与[Web 部署清单](../../dist/planet/manifest.json)。
- [设计取舍](../../art-direction/mobile-interaction-r6.md)：图标弹跳、半突出加号与双列作品，均来自用户提供的录像和本项目内容。本轮没有新生成美术资源。

**本轮文件。** `ui/src/planet-dock.css`、`planet-dock.js`、`motion.js` 实现固定标签与图标反馈；`ui/src/planet.js`、`planet-feed-r6.css` 与 `ui/tools/build.py` 实现两列作品。`android-preview/app/src/main/java/campus/jianz/preview/MainActivity.java` 将触屏操作交给系统触感设置；网页版不要求触感权限。安卓验收工具以首屏 CTA 确认返回，再独立实点作品「试用」并运行样例。突出区触点在栏面上方，截图像素与设备坐标均在竖屏报告中。模拟器无法验证马达振感、占屏软键盘或 iOS 安全区；已恢复本轮使用的模拟器配置并关闭实例。

**恢复上一版。** 本目录根的两份 HTML 与 `verified-r5/` 中的 ZIP、APK 是上一版的成品；其单页 SHA-256 为 `15972fb1ce3626f3d32ce1afbe07d24890a1e75849ff1bb4b65b2b76b3ec6c2c`。回查源码用 `nav/`、`feed/`、`android/` 和 `ui/tools/` 内同名备份；`planet-feed-r6.css` 是本轮新增。只需对照成品时，直接打开备份 HTML，无须覆盖当前文件。

**复跑。** 在项目根运行 `python ui/tools/build.py` 后，运行 `python ui/tools/verify_planet_release.py`、`python ui/previews/planet-polish-r6/feed/verify.py`、`python ui/previews/planet-polish-r6/dock/verify.py`。录屏工具 `dock/record_motion.py` 与 `dock/record_navigation.py` 保存在本轮验收目录。Web 打包、截图归档、APK 设备验收及交付核验的顺序见[交付说明](../../../灵感星球-前端交付与验收.md)。
