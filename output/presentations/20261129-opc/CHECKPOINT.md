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


## 最终交付

- 已完成 14 页 1600×900、16:9 PPTX：deliverables/灵感星球-OPC项目介绍.pptx（13,014,925 bytes）。
- 文字、表格、演讲备注可编辑，14份演讲备注包含讲述建议与事实来源。
- 三张主视觉均通过 agent3.shyfai.cn/v1/images/edits、gpt-image-2.6-cdn 生成，3840×2160 PNG；提示词在 prompts，回执与最终图在 assets。
- 当前 Web 服务采集 9 张完整截图及 3 张2倍像素控件局部，采集说明在 assets/captures/capture-manifest.md。
- 14页逐页渲染目检通过，独立审查在 build/visual-review-01-07.md、visual-review-08-14.md。
- 文件结构、14页数、16:9尺寸、字体、两张原生表格、Artifact Tool重新导入均通过，0 findings / 0 warnings，详见 build/validation.json。
- 包内XML检查没有鉴权密钥或Bearer令牌。仅复用用户此前提供的密钥于本机内存，未写入项目。
- 最终SHA256：2fa5273eddbaa5b41e2788bfa327bd9a34c6380e2689674b6bc12ba49e4afa3a。
- 可编辑PPTX已完成。尚未在原生PowerPoint客户端打开验证。

## 过程记录

- 首轮三张生图发生ConnectionError；缩小传输用参考图后仍有一次连接失败，随后原授权和模型目录检验通过，同一幂等请求重发成功，其他两张成功返回。失败回执保存在assets/request-history。
- 首次主稿补丁因格式校验失败，无半成品落盘，已分段完成。
- 附加PDF导出遇到插件运行时Worker缺失，已跳过该附加产物。正式PPTX与PNG渲染完成。
- Finalizer首次因缺少原生表格owner验证规则停止，补齐第6与13页规则后全项通过。

## 恢复入口

- 主构建：build/build_deck.mjs。
- 正式验证：build/finalize_deck.mjs；Finalizer不覆盖既有交付文件，修改时使用新终稿文件名。
- 讲述材料：讲述与事实来源.md。
- 页面预览：previews/slide-01.png 至 slide-14.png；全稿概览 previews/overview.webp。
- 项目业务源码与运行服务没有改动。
