# 2026-11-23 · 手机交互第三轮检查点

本轮以用户在 438 × 533 预览中标记的搜索框和底栏加号为起点，同时修正同组栏目切换时的位置漂移。首页预览和安卓内嵌预览使用相同的前端。

| 项目 | 冻结值或位置 |
| --- | --- |
| 独立 HTML | 两个入口均为 2,124,358 字节；SHA-256 `1b59e92f37634a1946351c4e143834e8c128fb85dd4b22bf4cae76e42ab51251` |
| 静态 Web 包 | [成品](../../dist/planet/planet-web.zip)，SHA-256 `467ecfe8cacd767203c68f8d7cf6c8db72862bd3555bb4deaeaa9ac2b33ed2ec` |
| 安卓预览包 | [成品](../../../android-preview/out/见作-安卓预览.apk)，SHA-256 `3274d023da496b5fcc7b7c182e4a8d1a5dc1f227b4a502a58e67c314afd50c84` |
| 设计证据 | [三组九张 4K 候选、提示词、回执、实拍](../../art-direction/interaction-r3/index.html) |
| 浏览器回归 | [14 份专项运行记录](../../previews/planet-release/regression/)：home、account、reading、studio、community、loader、navigation、interaction、spacing、timeline、scrollnav、search-input、compose、dock-stability 均通过。 |
| 逐屏检查 | [50 个页面和状态](../../previews/planet-release/index.html) · [交付一致性记录](../../previews/planet-release/delivery.json) |

**取回改版前的内容：** `home-before.html` 可单独离线预览旧首页；`src/`、`tools/`、`art-direction/` 保存轮次开始前的源码、工具和交付说明，`web/` 保存旧 ZIP 和清单，`android/previous-release/` 保存旧 APK 及其验证记录。先在单独目录打开或比对这些文件，避免覆盖现用版本。`report-before/` 仅为整理最终报告前的备份，不属于旧版成品。

导航坐标明细存于 [dock-stability.json](../../previews/planet-interaction/dock-stability.json)。需要单独复测时，在项目根目录运行 `python -X utf8 ui/tools/verify_planet_release.py dock-stability`：该命令将逐项坐标与本次通过记录写入不同目录，不需要重建前端或重新生图。

本次不代表上架审核通过。多人账户、跨设备数据、内容治理和生产签名仍需对接；模拟器结论和桌面 Chrome 手机视口的结论不替代真机验收。
