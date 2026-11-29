# 灵感星球 · 校园 AI 创作社区

面向校园创作者的原生 JavaScript/CSS 单页应用原型，包含首页、作品广场、搜索、作品详情、发布、论坛、消息和个人中心，并带有一套独立的团队评审批注分发流程。

## 目录

- `ui/src/`：页面、组件、交互、样式和数据的源码。
- `ui/assets/`：字体、作品封面和吉祥物等运行资产。
- `ui/tools/`：构建、打包和 Playwright 验收脚本。
- `ui/design/`、`design-system/`：设计规范、参考与审查文档。
- `ui/checkpoints/`：阶段检查点、发布哈希与回退信息。
- `ui/team-review-deploy/`：团队评审站打包、部署和 QA 工具。
- `灵感星球-首页预览.html`：当前可交付单页构建，可直接打开预览。

`ui/previews/`、`ui/dist/`、各类 `build/`、依赖目录和压缩包属于生成物，默认不进入 Git。

## 本地运行

```powershell
& 'C:/Program Files/AutoClaw/resources/python/python.exe' -c "import sys; sys.path.insert(0,'E:/opc项目/ui/tools'); from build import build; build(); build('E:/opc项目/ui/design/20261126-figma-current-ui/build')"
& 'C:/Program Files/AutoClaw/resources/python/python.exe' 'E:/opc项目/ui/design/20261126-figma-current-ui/serve_import.py'
```

浏览器打开 `http://127.0.0.1:8792/app`。也可以直接打开根目录的 `灵感星球-首页预览.html`。

## Git 工作流

每次完成一项可验收的修改后执行：

```powershell
.\git-save.ps1 "说明这次改了什么"
```

脚本会检查暂存内容、拒绝空提交，并在已配置 `origin` 时自动推送。手动流程等价于：

```powershell
git status
git add -A
git diff --cached
git commit -m "说明这次改了什么"
git push
```

## 首次连接远程仓库

先在 GitHub、Gitee 或其他 Git 服务创建空仓库，不要把 README 或 `.gitignore` 重复初始化。随后在项目根目录执行：

```powershell
git remote add origin <仓库地址>
git push -u origin main
```

之后每次提交都会有独立记录；`git log --oneline --decorate` 可查看历史，`git show <提交编号>` 可查看一次修改的完整差异。
