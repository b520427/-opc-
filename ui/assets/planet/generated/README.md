此目录保存已选定、用于前端展示的独立插画。原始参考图和候选设计稿保存在目录外。

| 文件 | 用途 |
| --- | --- |
| `hero.webp` | 首页首屏右侧小龙 |
| `discussion.webp` | 首页讨论入口小龙 |
| `campus-ai.webp` | 校园智能助手作品封面 |
| `image-studio.webp` | 图像风格工坊作品封面 |
| `focus-timer.webp` | 学习专注计时器作品封面 |
| `loader.webp` | 小龙吐火循环，2560×320 单行八帧 |
| `scribe.webp` | 发布、编辑与申请表单的书写小龙 |
| `reader.webp` | 个人书架、阅读相关空态 |
| `lookup.webp` | 搜索和目录的无结果占位 |
| `folder.webp` | 导师候选夹空态 |

在项目根目录执行 `python ui/tools/planet_assets.py hero <原图路径> --max-edge 1024`，将 `hero` 换为对应文件名去掉扩展名即可处理其他素材。工具保留整幅画布、透明通道和动画帧，等比缩小过大的源图。图集可指定更大的 `--max-edge` 以留足单帧分辨率。

运行 `python ui/tools/build.py` 后，两份独立 HTML 的 `planet-assets-data` 均包含以上十个键，值为可离线使用的 WebP 数据地址。任何必需素材缺失或无法解码时，构建会列出具体路径并保留上次生成的 HTML。`python ui/tools/planet_loader_atlas.py` 从入选动作稿重新生成已对齐的图集。
