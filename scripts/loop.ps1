# Windows PowerShell. Usage: .\scripts\loop.ps1 -MaxIters 5
# (messages are in English on purpose: Windows PowerShell 5.1 can garble non-ASCII text in scripts)
param([int]$MaxIters = 10, [int]$MaxTurns = 60)
Set-Location (Join-Path $PSScriptRoot "..")

$State  = "aidlc-docs/aidlc-state.md"
$Prompt = "Read aidlc-docs/iterate.md and follow it exactly for one iteration."
function Get-Field($name) {
  $m = Select-String -Path $State -Pattern "^${name}:\s*(\S+)" -Encoding UTF8 | Select-Object -First 1
  if ($m) { return $m.Matches[0].Groups[1].Value } else { return "" }
}

New-Item -ItemType Directory -Force logs | Out-Null
if (-not (Test-Path .git)) { git init -q; git add -A; git commit -qm "initial context" }

for ($i = 1; $i -le $MaxIters; $i++) {
  $status = Get-Field "STATUS"
  if ($status -ne "ACTIVE") { Write-Host "[loop] STATUS=$status -> stop. Check $State"; break }
  $before = Get-Field "ITERATION"

  $log = "logs/iter-$(Get-Date -Format yyyyMMdd-HHmmss).log"
  Write-Host "[loop] iteration $i/$MaxIters -> $log"
  claude -p $Prompt --permission-mode acceptEdits --max-turns $MaxTurns `
    --allowedTools "Bash(python:*)" "Bash(py:*)" "Bash(pip:*)" "Bash(uv:*)" "Bash(ls:*)" "Bash(mkdir:*)" "Bash(cat:*)" "Bash(nvidia-smi:*)" "Bash(curl:*)" `
    2>&1 | Tee-Object -FilePath $log

  git add -A; git commit -qm "loop iter $i" 2>$null

  if ((Get-Field "ITERATION") -eq $before) { Write-Host "[loop] ITERATION unchanged -> no progress, stop. See $log"; break }
}
