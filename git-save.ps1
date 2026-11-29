param(
  [Parameter(Mandatory = $true, Position = 0)]
  [ValidateNotNullOrEmpty()]
  [string]$Message
)

$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath $PSScriptRoot

git rev-parse --is-inside-work-tree | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Not inside a Git repository.' }

git add -A
if ($LASTEXITCODE -ne 0) { throw 'git add failed.' }

git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Staged content failed validation.' }

$stagedFiles = @(git diff --cached --name-only)
if ($LASTEXITCODE -ne 0) { throw 'Could not read staged files.' }
if ($stagedFiles.Count -eq 0) {
  Write-Host 'No changes to commit.'
  exit 0
}

git commit -m $Message
if ($LASTEXITCODE -ne 0) { throw 'git commit failed.' }

$remotes = git remote
if ($remotes -contains 'origin') {
  git push
  if ($LASTEXITCODE -ne 0) { throw 'Commit created, but git push failed.' }
} else {
  Write-Host 'Local commit created. Configure origin, then run git push.'
}
