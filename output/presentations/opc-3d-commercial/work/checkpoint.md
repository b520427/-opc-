# 灵感星球 3D 商业版交付记录

已完成 9 页新版 PPTX 和 PDF。用户最终指定的方向是以官方 3D 小龙为主、每页完整场景背景、动作合理且有视觉冲击。旧版画方向已停止，本版独立存放。

## 交付

- `../交付/灵感星球-校园AI作品交流与孵化计划-3D商业版.pptx`
- `../交付/灵感星球-校园AI作品交流与孵化计划-3D商业版.pdf`
- `../交付/整套预览-3D商业版.jpg`

## 构建与素材

构建入口为本目录 `make-deck.cjs`。运行时 NODE_PATH 指向本机 Codex runtime 的 node_modules。标题、正文与试点数字是 PowerPoint 原生可编辑文字；每页底层为一张 2560×1440 的完整生成场景，小龙与道具、光照、阴影一起生成。没有额外透明小龙叠加。

9 张背景在 `E:/opc项目/output/presentations/opc-value-edition/art/3d/`。生成脚本为该版本 work 目录的 `generate_3d_value_art.py`，提示词和脱敏回执位于其 `work/3d/`。图片直接请求用户指定的 `https://agent3.shyfai.cn/v1/images/edits`，模型 `gpt-image-2.6-cdn`。本记录和交付文件不含 API 密钥。

## 内容与事实

主题覆盖校园 AI 应用、学生交流共创、学校发现与选赛、企业授权扶持、知识复用、OPC 互测运营、首轮目标和参与邀请。项目事实依据根目录《见作-项目需求与功能总表.md》。5 件作品、15 名试用者、至少 3 件作品各获 2 名独立用户有效试用、2 件作品更新、1 位教师约定指导均为计划目标。学校人工决定推荐，企业合作依作者授权与双方约定。没有 App 截图、UI 展示或具体作品案例。

## 验收

- PPTX 结构校验：All validations PASSED!
- LibreOffice 成功导出 9 页 PDF。
- 9 页逐页目检；第 3、5、7 页文字与亮色道具相交的问题已修正并重新渲染。
- PDF 与 PPTX 文本对照未发现缺失，文字边界均在页面内。
- 包结构确认：9 页、9 页备注、9 张场景背景，每页 0 个额外图片形状。
- 最新 PPTX SHA256：`998cc831de604666fa1b142634cae8c94de9bc402557fb5299a16314a7b00bcf`
- 最新 PDF SHA256：`e6466998fe3b15ae17d986901caddcdd2673da4041e630be89725a1852990b36`

完整机器记录见 `delivery-manifest.json`。实际检查使用 LibreOffice/PDF 渲染，未宣称在 Microsoft PowerPoint 中打开验收。
