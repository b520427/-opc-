# R7 字体回滚点

`assets-type/` 是迭代前完整的 Noto Sans SC 界面分片、清单和许可。`build.py`、`subset_type.py`、`planet-loader.js`、`planet-shell.css`、`planet-feed-r6.css` 是开始 R7 前的字体与排版上下文。

R7 字体改动落在 `ui/src/planet-type-r7.css`、`ui/tools/build.py` 的字体清单与许可段、`ui/tools/subset_planet_roles.py` 及 `ui/assets/type/r7/`。构建中 CSS 加载列表、启动标题预热、其他页面工作由并行任务整合。单独恢复字体时仅还原字体生成和许可部分，再从整合后的列表移除 `planet-type-r7.css`，保留其他 R7 模块。字体专项未写两份正式 HTML。

已完成的图像、浏览器测量、复验脚本和包体指标见 [R7 字体专项](../../../previews/planet-polish-r7/type/README.md)。正式页面 SHA-256 为 `edd236a58e1a8aa3679959f9e022e332c6f76f31735fd747df7327d04ff7a073`。
