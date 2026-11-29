param(
  [Parameter(Mandatory = $true, Position = 0)]
  [ValidateNotNullOrEmpty()]
  [string]$Message
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

git rev-parse --is-inside-work-tree *> $null
git add -A
git diff --cached --check

if (git diff --cached --quiet) {
  Write-Host '没有可提交的修改。'
  exit 0
}

git commit -m $Message

$remotes = git remote
if ($remotes -contains 'origin') {
  git push
} else {
  Write-Host '已创建本地提交。配置 origin 后可运行 git push。'
}
