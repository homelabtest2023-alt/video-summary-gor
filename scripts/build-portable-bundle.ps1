param(
  [string]$OutputRoot = "D:\App_Projects\video-summary-gor-v2\portable-dist\VideoSummaryGor"
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$desktopExe = Join-Path $projectRoot "VideoSummaryGor.exe"
$runtimeDir = Join-Path $projectRoot "runtime"
$modelsDir = Join-Path $projectRoot "models"
$dataDir = Join-Path $projectRoot "data"
$planFile = Join-Path $projectRoot "PORTABLE_DESKTOP_PLAN.md"

if (-not (Test-Path $desktopExe)) {
  throw "Desktop executable not found: $desktopExe"
}

if (Test-Path $OutputRoot) {
  Remove-Item -Recurse -Force $OutputRoot
}

New-Item -ItemType Directory -Force -Path $OutputRoot | Out-Null
Copy-Item -Path $desktopExe -Destination (Join-Path $OutputRoot "VideoSummaryGor.exe") -Force

if (Test-Path $runtimeDir) {
  Copy-Item -Path $runtimeDir -Destination $OutputRoot -Recurse -Force
}

if (Test-Path $modelsDir) {
  Copy-Item -Path $modelsDir -Destination $OutputRoot -Recurse -Force
} else {
  New-Item -ItemType Directory -Force -Path (Join-Path $OutputRoot "models\whisper") | Out-Null
}

if (Test-Path $dataDir) {
  Copy-Item -Path $dataDir -Destination $OutputRoot -Recurse -Force
} else {
  New-Item -ItemType Directory -Force -Path (Join-Path $OutputRoot "data\uploads") | Out-Null
  New-Item -ItemType Directory -Force -Path (Join-Path $OutputRoot "data\output") | Out-Null
}

New-Item -ItemType Directory -Force -Path (Join-Path $OutputRoot "logs") | Out-Null

if (Test-Path $planFile) {
  Copy-Item -Path $planFile -Destination (Join-Path $OutputRoot "PORTABLE_DESKTOP_PLAN.md") -Force
}

Write-Host "Portable bundle created at: $OutputRoot"
