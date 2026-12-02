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
$Root       = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ChannelDir = Split-Path -Parent $Root
$SkillsDir  = Join-Path $env:USERPROFILE ".gemini\config\skills"
$Skills     = @("motlab","motlab-assets","shortform-visual-craft","youtube-api-setup","blender-animation","blender-camera-cinematography","blender-lighting","threejs-animation","threejs-postprocessing")

Set-Location $Root
if ($Action -eq "pull") {
    git pull --rebase
    Copy-Item -Path "_sync\CHANNEL_GEMINI.md" -Destination (Join-Path $ChannelDir "GEMINI.md") -Force
    New-Item -ItemType Directory -Force -Path $SkillsDir | Out-Null
    foreach ($s in $Skills) {
        $src = Join-Path $Root "_sync\skills\$s"
        if (Test-Path $src) {
            Copy-Item -Path $src -Destination $SkillsDir -Recurse -Force
        }
    }
    Write-Host "Synced Windows <- GitHub (GEMINI.md + Global Skills + Code + Feedback updated!)" -ForegroundColor Green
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
    git commit -m $Message
    git push
    Write-Host "Synced Windows -> GitHub!" -ForegroundColor Green
}
