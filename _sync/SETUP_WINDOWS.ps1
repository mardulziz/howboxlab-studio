<#
.SYNOPSIS
  1-Click Windows Setup for HOWBOXLAB (after `git clone` into C:\Users\<USER>\Documents\CHANNEL\HOWBOXLAB).
.USAGE
  Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
  .\_sync\SETUP_WINDOWS.ps1
#>

$ErrorActionPreference = "Stop"
$HowboxDir   = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ChannelRoot = Split-Path -Parent $HowboxDir
$SkillsDst   = Join-Path $env:USERPROFILE ".gemini\config\skills"

Write-Host "`n=== [1/5] Installing Engines via winget (Python 3.12, Node.js LTS, FFmpeg, Blender) ===" -ForegroundColor Cyan
foreach ($pkg in @("Python.Python.3.12", "OpenJS.NodeJS.LTS", "Gyan.FFmpeg", "BlenderFoundation.Blender")) {
    Write-Host "  -> $pkg" -ForegroundColor Gray
    winget install --id $pkg -e --accept-source-agreements --accept-package-agreements --silent | Out-Null
}
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")

Write-Host "`n=== [2/5] Installing Motlab CLI globally ===" -ForegroundColor Cyan
npm install -g motlab

Write-Host "`n=== [3/5] Applying Shared Brain (CHANNEL\GEMINI.md + 9 Global Skills) ===" -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $SkillsDst | Out-Null
Copy-Item -Path (Join-Path $HowboxDir "_sync\CHANNEL_GEMINI.md") -Destination (Join-Path $ChannelRoot "GEMINI.md") -Force
Copy-Item -Path (Join-Path $HowboxDir "_sync\skills\*") -Destination $SkillsDst -Recurse -Force

Write-Host "`n=== [4/5] Building Native Windows Python .venv (YouTube API + Gemini v1beta TTS + Foley/Pillow) ===" -ForegroundColor Cyan
Set-Location $HowboxDir
if (Test-Path ".venv") { Remove-Item -Recurse -Force ".venv" }
py -3.12 -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
& ".\.venv\Scripts\python.exe" -m pip install --quiet `
    google-api-python-client google-auth-oauthlib google-genai numpy scipy pillow yt-dlp requests

Write-Host "`n=== [5/5] Verifying Setup ===" -ForegroundColor Cyan
if (Test-Path (Join-Path $HowboxDir "secrets\yt_token.json")) {
    & ".\.venv\Scripts\python.exe" "scripts\yt_upload.py" --auth
} else {
    Write-Host "  [!] Unzip HOWBOXLAB_SECRETS_ONLY.zip into '$HowboxDir' then run: .\.venv\Scripts\python.exe scripts\yt_upload.py --auth" -ForegroundColor Yellow
}
motlab doctor
Write-Host "`nREADY! Open '$HowboxDir' in Antigravity on Windows." -ForegroundColor Green
