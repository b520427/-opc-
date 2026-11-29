# 中文标题粗宋体与 Office 渲染核验

正式标题字体：**Noto Serif SC Black**。本次直接取得 Google Fonts 官方 CDN 返回的完整静态 900 字重 TrueType，未改名、未变形、未转曲、无需从可变字体二次实例化。

## 精确字体信息

| 项目 | 结果 |
| --- | --- |
| Windows family，name ID 1 | `Noto Serif SC Black` |
| Windows subfamily，name ID 2 | `Regular` |
| Full name，name ID 4 | `Noto Serif SC Black` |
| PostScript，name ID 6 | `NotoSerifSC-Black` |
| Typographic family，name ID 16 | `Noto Serif SC` |
| Typographic style，name ID 17 | `Black` |
| OS/2.usWeightClass | `900` |
| OS/2.fsType | `0`，允许安装与嵌入 |
| 轮廓 | TrueType `glyf` |
| 可变轴 | 无 `fvar`，真实静态字体 |
| 原文件 SHA-256 | `0229a09de5a93334b425f4a1933d7fb8532a34a61546b478bf13b06615449b4d` |

在 `pptxgenjs` 中使用 `fontFace: "Noto Serif SC Black", bold: false`。此文件已经是 900 粗度，再加 `bold: true` 可能导致软件合成额外描粗。需中文、英数都采用该字体时，保持语言/东亚字体设定一致，避免同一标题中被主题字体覆写。

项目原文件：`NotoSerifSC-googlefonts-w900.ttf`。

当前用户安装路径：`C:\Users\Administrator\AppData\Local\Microsoft\Windows\Fonts\NotoSerifSC-Black-GoogleFonts.ttf`。只写入了本次字体文件以及对应的 HKCU Fonts 项，未变更其他字体。`register_font.py` 可重放注册，并保留来源及哈希到 `font-manifest.json`。

## 可信来源与许可证

- 官方 CSS：<https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@900&display=swap>。原响应保存为 `googlefonts-source.css`。
- 字体 URL：<https://fonts.gstatic.com/s/notoserifsc/v36/H4cyBXePl9DZ0Xe7gG9cyOj7uK2-n-D2rd4FY7QrrCWv.ttf>。
- 原始 OFL：<https://api.github.com/repos/google/fonts/contents/ofl/notoserifsc/OFL.txt>，Git blob SHA `94d1bf7b52481343e2983fb7751e8b7abe1ea07b`。原文保存为 `OFL.txt`。
- 许可为 SIL Open Font License 1.1。字体内部版权信息为 `(c) 2017-2024 Adobe (http://www.adobe.com/).`，源包 OFL 保留了 Google 的版权行。分发本文件时应原样保留字体及 `OFL.txt`，不要只拷字体遗漏许可。

最初尝试 raw.githubusercontent.com 因 TLS 连接重置失败，未产生字体。随后通过官方 Google Fonts CSS/CDN 下载成功，通过 GitHub API 取得原许可证，未使用第三方字体镜像。

## 实际渲染证据

`font-smoke.cjs` 生成一页静态标题试样 `font-smoke.pptx`，使用已安装字体。LibreOffice 实际转换为 `font-smoke.pdf`；PDF 字体资源为：

```text
BAAAAA+NotoSerifSC-Black / TrueType
CAAAAA+NotoSerifSC-Black / TrueType
DAAAAA+MicrosoftYaHei / TrueType
```

`font-smoke-lo.png` 由这个 PDF 渲染，已打开完整预览目检。中文标题的粗细、宋体三角衬线、弯钩、英文字形均正确，没有方框、缺字或替代为黑体。PDF 内正确嵌入字体子集，适合跨设备预览和投影。

## LibreOffice 渲染命令

已确认本机：`C:\Program Files\LibreOffice\program\soffice.com`。

每次使用独立的 `-env:UserInstallation=file:///...`，避免串用已打开窗口的配置。新建的 Python 包装脚本 `render_with_libreoffice.py` 自动分配临时 profile，不动输入 PPTX：

```powershell
& 'E:\python\python.exe' 'E:\opc项目\output\presentations\opc-value-edition\work\typography\render_with_libreoffice.py' 'ABSOLUTE_DECK.pptx' --outdir 'ABSOLUTE_RENDER_DIR'
```

如目的地已有同名 PDF，先选择新目录或显式使用 `--overwrite`。LibreOffice `impress_pdf_Export` 已用本次试样实跑成功，耗时约 5 秒。

## PPTX 验证所需 Python

`pptx` Skill 的 `scripts/office/validate.py` 使用 `defusedxml` 和 `lxml`。本机 `E:\python\python.exe` 自带 `lxml`，缺 `defusedxml`。本次只将 `defusedxml` 和字体工具 `fontTools` 安装到本任务的 `pydeps`，未修改全局 Python。

用包装脚本自动加入任务依赖路径：

```powershell
& 'E:\python\python.exe' 'E:\opc项目\output\presentations\opc-value-edition\work\typography\validate_with_deps.py' 'ABSOLUTE_DECK.pptx'
```

模板派生稿可继续加 `--original ABSOLUTE_SOURCE.pptx`。不要给生成稿加 `--auto-repair` 来掩盖生成器错误。

试样实际结果：`All validations PASSED!`。附带提示 ZIP 有 19 个显式文件夹条目，建议发布时重打包只保留文件成员，减少云平台兼容风险；这不是字体错误。

## 便携性与嵌入边界

- **本机 LibreOffice 的正确 family 已实际验证。** 当前 Windows 用户的桌面 Office 软件可使用安装后的字体。
- **原生 PowerPoint 尚未验证。** 本机未发现 `POWERPNT.EXE` 的默认安装路径或 App Paths 注册项，因此没有进行 PowerPoint COM 转换、保存或修复提示测试。
- **未向正式 PPTX 手写注入字体包。** 现有生成库与 Skill 未暴露经过验证的 PresentationML 字体嵌入 API，本机也无原生 PowerPoint 作为落地验收。虽然该 TTF 的 fsType 允许嵌入，许可允许不代表 `.fntdata`、字体关系和混淆格式已正确实现。不以未验证的封装破坏主稿。
- 向其他电脑交付可编辑 PPTX 时，连同此 TTF 与 OFL 一并提供，并安装字体后再打开；或者提供已在 PDF 内嵌子集的最终 PDF 作为固定展示版本。PDF 不替代可编辑主稿。

字体工作已完成，主稿不需要等待 PPTX 内嵌方案，可直接以 `Noto Serif SC Black` 开始排版与 LibreOffice 全稿 QA。
