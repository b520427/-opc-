# 灵感星球 OPC 项目演示文稿

日期：2026-11-29。任务：依据项目事实制作 16:9 中文产品介绍与 OPC 路演 PPT，使用用户指定的 Shyfai API 生成专用 IP 视觉，不通过浏览器点击生图。

## 已确认

- 当前界面品牌为“灵感星球”，早期业务文档使用“见作”，本稿统一为“灵感星球 / 校园 AI 作品试用与孵化平台”。
- 业务来源：根目录《见作-项目需求与功能总表.md》，最新 UI 来源为 `ui/checkpoints/ux-flow-20261128` 与 `ui/checkpoints/dock-reference-20261129`。
- 实际 UI 截图来自 `ui/previews/dock-reference-20261129/live-qa`，其中数值为演示样例，不作为真实运营指标。
- 两张唯一角色身份参考：`ui/assets/planet/mascot-turnaround.png`、`mascot-actions.png`。
- 已读 presentations、frontend-design、ai-icon-generation、imagegen，以及 IP/静态场景专项参考。
- Spaces 与 load_workspace_dependencies 工具在当前会话无法发现。已找到插件自带的本机 `@oai/artifact-tool` 运行库，将使用同一插件运行库生成可编辑 PPTX。
- 计划 14 页，涵盖定位、需求假设、作品档案、互测路径、发现、反馈、社区、导师、榜单规则、现有原型、交互细节、OPC运营、定价假设、试点目标。

## 视觉规格

采用蓝紫小龙、钴蓝、冰蓝、深墨蓝与中性白，文字使用可编辑原生文本。封面与收尾为大幅 IP 画面，中段以真实页面与平面排版交替。图片不生成精确中文或伪造产品 UI，页面实拍标注演示边界。

## 进行中

- 生成 3 张 3840×2160 独立场景：作品登场、反馈工作台、校园展廊。
- 验证 bundled runtime 的中文渲染、PPTX 导出及图片 API。
- 逐页内容与演讲备注编排。

## 下一步

检查 API 输出与角色一致性，构建 14 页 PPTX，逐页渲染检查，校验文本/边界/事实，交付可编辑演示文稿。
