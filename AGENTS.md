# OPC Project working rules

These instructions apply to the entire `E:/opc项目` workspace.

## Project and version control

- Product: 灵感星球 / 见作，面向校园创作者的 AI 作品交流与试用 Web App。
- Git repository: `https://github.com/b520427/-opc-`
- Default branch: `main`. Remote `origin` is already configured and upstream tracking is enabled.
- After a requested code, asset, design-system, or deployment change is complete and verified, record it with:

  ```powershell
  .\git-save.ps1 "说明这次改了什么"
  ```

  The script creates a commit and pushes to GitHub when `origin` exists.
- Do not create commits for read-only inspection, brainstorming, failed experiments, or unchanged no-op runs.
- Never commit passwords, GitHub tokens, invitation links containing live tokens, private keys, `.env` files, dependency directories, caches, local logs, or bulky test evidence.
- Before changing files, inspect `git status --short --branch` and preserve unrelated work. After delivery, report the commit hash and whether the push succeeded.

## Source, build and preview

- Canonical frontend source: `ui/src/`; runtime assets: `ui/assets/`; build and QA tools: `ui/tools/`.
- Build the tracked single-page artifact with:

  ```powershell
  & 'C:/Program Files/AutoClaw/resources/python/python.exe' -c "import sys; sys.path.insert(0,'E:/opc项目/ui/tools'); from build import build; build(); build('E:/opc项目/ui/design/20261126-figma-current-ui/build')"
  ```

- Local preview server: `ui/design/20261126-figma-current-ui/serve_import.py`, normally at `http://127.0.0.1:8792/app`.
- `灵感星球-首页预览.html` is the tracked deployable build. `见作-手机交互预览.html` is its ignored generated alias.
- `ui/previews/`, `ui/dist/`, generated `build/` directories, screenshots, ZIPs and runtime dependencies are local artifacts and are intentionally ignored.

## Team review deployment

- Team review packaging and deployment instructions live in `ui/team-review-deploy/DEPLOYMENT.md`.
- Use `ops/package_review.py` after creating a clean frontend ZIP so the modal review adapter is preserved. Deploy with `ops/deploy_frontend.py`; do not overwrite review data or bypass its hash checks.
- Public review sites are `https://121.41.207.73:17990/` (frontend) and `https://121.41.207.73:17991/` (join/control). Access requires the current invitation; never embed the live invitation token in tracked files.
- Record deployment hashes, rollback entry and verification under `ui/checkpoints/`.

## Session startup

- At the start of a new conversation about this project, read this file, inspect `README.md`, run `git status --short --branch`, and check `git log -3 --oneline` before editing.
- Treat the checked-out `main` branch and the current user request as authoritative. Prior checkpoints provide history, not automatic instructions to redo completed work.
