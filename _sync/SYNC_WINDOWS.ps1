<#
.SYNOPSIS
  2-Way Sync Helper for Windows:
    .\_sync\SYNC_WINDOWS.ps1 pull
    .\_sync\SYNC_WINDOWS.ps1 push "Finished Ep 03 + feedback"
#>
param(
    [ValidateSet("pull","push")]
    [string]$Action = "pull",
    [string]$Message = "Sync update from Windows"
)

$ErrorActionPreference = "Stop"
$sw         = [System.Diagnostics.Stopwatch]::StartNew()
$Root       = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ChannelDir = Split-Path -Parent $Root
$SkillsDir  = Join-Path $env:USERPROFILE ".gemini\config\skills"
$Skills     = @("motlab","motlab-assets","music-scout","shortform-visual-craft","youtube-api-setup","blender-animation","blender-camera-cinematography","blender-lighting","threejs-animation","threejs-postprocessing")

# Ensure git is available even if IDE session hasn't reloaded Machine PATH yet
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    foreach ($gitDir in @("C:\Program Files\Git\cmd", "C:\Program Files (x86)\Git\cmd", "$env:LOCALAPPDATA\Programs\Git\cmd")) {
        if (Test-Path (Join-Path $gitDir "git.exe")) {
            $env:Path = "$gitDir;$env:Path"
            break
        }
    }
}

Set-Location $Root
if ($Action -eq "pull") {
    git pull --rebase --autostash
    Copy-Item -Path "_sync\CHANNEL_GEMINI.md" -Destination (Join-Path $ChannelDir "GEMINI.md") -Force
    New-Item -ItemType Directory -Force -Path $SkillsDir | Out-Null
    foreach ($s in $Skills) {
        $src = Join-Path $Root "_sync\skills\$s"
        if (Test-Path $src) {
            Copy-Item -Path $src -Destination $SkillsDir -Recurse -Force
        }
    }
    $sw.Stop()
    Write-Host ("Synced Windows <- GitHub in {0:N1}s (GEMINI.md + Global Skills + Code updated!)" -f $sw.Elapsed.TotalSeconds) -ForegroundColor Green
} else {
    Copy-Item -Path (Join-Path $ChannelDir "GEMINI.md") -Destination "_sync\CHANNEL_GEMINI.md" -Force
    foreach ($s in $Skills) {
        $src = Join-Path $SkillsDir $s
        if (Test-Path $src) {
            $dst = Join-Path $Root "_sync\skills\$s"
            if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
            Copy-Item -Path $src -Destination (Join-Path $Root "_sync\skills") -Recurse -Force
        }
    }
    git add -A
    $changes = git status --porcelain
    if ($changes) {
        git commit -m $Message
    } else {
        Write-Host "No new local changes to commit; pushing any pending commits..." -ForegroundColor Yellow
    }
    git push
    $sw.Stop()
    Write-Host ("Synced Windows -> GitHub in {0:N1}s!" -f $sw.Elapsed.TotalSeconds) -ForegroundColor Green
}
