# UI 参考对照与改版计划

2026-11-25。本目录是设计评审交付，不是已经改好的产品。

## 从这里看

1. **打开 `review.html`**：8个审查主题，当前/参考截图并排，可切换状态、放大原图与查看结构线框。可直接在浏览器中打开本地文件，无需安装依赖。
2. **阅读 `DESIGN-PLAN.md`**：完整对照结论、组件规范、四根页及二级页方案、路由导航规则、实施顺序与验收条件。
3. 按需要查看三份专项审查：
   - `reference-audit.md`：视觉层级与IP。
   - `typography-controls-audit.md`：字体、输入和分类控件的源码/运行证据。
   - `architecture-audit.md`：功能保留、信息结构和交互状态。

## 证据

- `references/`：用户提供的10张参考图，原始来源与哈希见 `references.json`。
- `current/`：本地干净构建的10个路由状态和2张聚焦截图，记录见 `current/capture.json`。
- `typography-controls-runtime.json`：Chrome实际字体、样式和字形覆盖。
- `verification/review-qa.json`：评审HTML的4视口交互检查。
- `verification/review-*.png`：评审页检查截图。
- `artifact-manifest.json`：交付文件校验清单。

## 本轮范围

只新增/完善本目录的设计资料，没有修改产品源码、重新构建产品或部署公网。
参考图中的品牌、IP和业务数据不是要复制的内容；不能从静态截图确认原App字体家族或动效。
下一轮仍保留用户要求的直接API生图、每轮三候选、手机竖版4K目标与先审图再实现流程。

右侧打开文件的请求已提交给Codex。启动本地HTTP预览服务的命令被自动审批拒绝（`blocked by policy`），因此没有新开评审服务器；可以直接使用本地HTML文件。
