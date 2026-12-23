# Opens the Power BI project in Power BI Desktop.
# Usage (PowerShell, from the project root):  .\tools\open_report.ps1
# Status: not yet tested on Windows.
param([string]$Project = "powerbi\CommandCenter.pbip")
$path = Join-Path (Get-Location) $Project
if (-not (Test-Path $path)) { Write-Error "BLOCKER: $path not found. Finish Phase 3 first."; exit 1 }
$running = Get-Process -Name "PBIDesktop" -ErrorAction SilentlyContinue
if ($running) { Write-Warning "Power BI Desktop is already running. Close it first if you are about to edit PBIR files." }
Start-Process -FilePath $path
Write-Output "Opening $path ... wait until the report has loaded, then press Home > Refresh."
