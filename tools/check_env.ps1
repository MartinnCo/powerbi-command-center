<#
.SYNOPSIS
  Checks that this PC has everything the project needs, and offers to install what is missing.

.DESCRIPTION
  Needs nothing but Windows PowerShell 5.1 (built into Windows 10/11). Run it right after you
  download or clone the repo, before unlocking kit\KICKSTART.md.enc.

  Checks: Windows, free disk space, Git, Python 3.10+, Python packages, Node.js 18+ and npm,
  Power BI Desktop, Claude Desktop, Claude Code, the Power BI Modeling MCP entry in Claude Desktop.

  Nothing is installed without asking. Installs use winget (Windows Package Manager).

.EXAMPLE
  cd "C:\path\to\dashboard-project"
  powershell -ExecutionPolicy Bypass -File tools\check_env.ps1

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools\check_env.ps1 -CheckOnly
#>
param(
    [switch]$CheckOnly,            # report only, never offer installs
    [string]$Report = "docs\setup-check.md"
)

$ErrorActionPreference = "Continue"
$results = New-Object System.Collections.Generic.List[object]

function Add-Result($name, $status, $found, $need, $fix) {
    $results.Add([pscustomobject]@{ Item = $name; Status = $status; Found = $found; Need = $need; Fix = $fix })
}

function Get-Appx($pattern) {
    # Get-AppxPackage is missing or unsupported in some PowerShell hosts; never fail the check on it
    try { return Get-AppxPackage -Name $pattern -ErrorAction Stop | Select-Object -First 1 } catch { return $null }
}

function Get-Cmd($name) { Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1 }

function Get-Version([string]$text) {
    if ($text -match '(\d+)\.(\d+)(\.(\d+))?') { return [version]("{0}.{1}.{2}" -f $Matches[1], $Matches[2], ($(if ($Matches[4]) { $Matches[4] } else { 0 }))) }
    return $null
}

Write-Host ""
Write-Host "Environment check for the Power BI + Claude project" -ForegroundColor Cyan
Write-Host "---------------------------------------------------"

# Windows
$os = try { Get-CimInstance Win32_OperatingSystem -ErrorAction Stop } catch { $null }
if ($os) { Add-Result "Windows" "OK" $os.Caption "Windows 10/11 (Power BI Desktop is Windows-only)" "" }
else { Add-Result "Windows" "MISSING" "not Windows" "Windows 10/11" "Use a Windows PC or VM for the Power BI Desktop steps" }

# Disk space on the drive that holds the project
$drive = (Get-Location).Drive
if ($drive) {
    $freeGb = [math]::Round($drive.Free / 1GB, 1)
    $st = if ($freeGb -ge 5) { "OK" } else { "LOW" }
    Add-Result "Free disk space ($($drive.Name):)" $st "$freeGb GB" "5 GB or more" "Free up space (Power BI and Claude caches grow)"
}

# winget (used for installs)
$winget = Get-Cmd "winget"
if ($winget) { Add-Result "winget" "OK" ((winget --version) 2>$null) "any" "" }
else { Add-Result "winget" "MISSING" "-" "any (for installs)" "Install 'App Installer' from Microsoft Store" }

# Git
$git = Get-Cmd "git"
if ($git) {
    $v = Get-Version ((git --version) 2>$null)
    Add-Result "Git" "OK" "$v" "any" ""
} else { Add-Result "Git" "MISSING" "-" "any" "winget:Git.Git" }

# Python (ignore the Microsoft Store alias stub that only opens the Store)
$py = $null; $pyVer = $null
foreach ($c in @("python", "py")) {
    $cmd = Get-Cmd $c
    if ($cmd -and $cmd.Source -notmatch "WindowsApps") {
        $out = (& $c --version) 2>&1
        $pyVer = Get-Version "$out"
        if ($pyVer) { $py = $c; break }
    }
}
if ($py -and $pyVer -ge [version]"3.10.0") { Add-Result "Python" "OK" "$pyVer ($py)" "3.10+" "" }
elseif ($py) { Add-Result "Python" "OLD" "$pyVer" "3.10+" "winget:Python.Python.3.12" }
else { Add-Result "Python" "MISSING" "-" "3.10+ (tick 'Add python.exe to PATH')" "winget:Python.Python.3.12" }

# Python packages: use the project's .venv if there is one, else the system Python
$pyPkg = $py; $pyWhere = "system Python"
$venvPy = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if (Test-Path $venvPy) { $pyPkg = $venvPy; $pyWhere = ".venv" }
if ($pyPkg) {
    foreach ($pkg in @("pandas", "numpy", "cryptography", "pillow")) {
        $mod = if ($pkg -eq "pillow") { "PIL" } else { $pkg }
        & $pyPkg -c "import $mod" 2>$null
        if ($LASTEXITCODE -eq 0) { Add-Result "Python package $pkg" "OK" "installed ($pyWhere)" "" "" }
        else { Add-Result "Python package $pkg" "MISSING" "- ($pyWhere)" "for scripts / kit_lock / palette" "pip:$pkg" }
    }
}

# Node.js + npm (Power BI Modeling MCP runs through npx)
$node = Get-Cmd "node"
if ($node) {
    $nv = Get-Version ((node -v) 2>$null)
    if ($nv -ge [version]"18.0.0") { Add-Result "Node.js" "OK" "$nv" "18+" "" }
    else { Add-Result "Node.js" "OLD" "$nv" "18+" "winget:OpenJS.NodeJS.LTS" }
    if (Get-Cmd "npm") { Add-Result "npm" "OK" ((npm -v) 2>$null) "any" "" }
    else { Add-Result "npm" "MISSING" "-" "any" "Reinstall Node.js LTS" }
} else { Add-Result "Node.js" "MISSING" "-" "18+" "winget:OpenJS.NodeJS.LTS" }

# Power BI Desktop (Store app or installer)
$pbiStore = Get-Appx "Microsoft.MicrosoftPowerBIDesktop"
$pbiExe = @("$env:ProgramFiles\Microsoft Power BI Desktop\bin\PBIDesktop.exe",
            "${env:ProgramFiles(x86)}\Microsoft Power BI Desktop\bin\PBIDesktop.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($pbiStore) { Add-Result "Power BI Desktop" "OK" "Store $($pbiStore.Version)" "recent (PBIP + PBIR)" "" }
elseif ($pbiExe) { Add-Result "Power BI Desktop" "OK" ((Get-Item $pbiExe).VersionInfo.ProductVersion) "recent (PBIP + PBIR)" "" }
else { Add-Result "Power BI Desktop" "MISSING" "-" "recent (PBIP + PBIR)" "winget:Microsoft.PowerBI" }

# Claude Desktop
$claudeDesk = @("$env:LOCALAPPDATA\AnthropicClaude", "$env:LOCALAPPDATA\Programs\Claude") | Where-Object { Test-Path $_ } | Select-Object -First 1
$claudeStore = Get-Appx "*Claude*"
if ($claudeDesk -or $claudeStore) { Add-Result "Claude Desktop" "OK" "installed" "optional (or Claude Code)" "" }
else { Add-Result "Claude Desktop" "OPTIONAL" "-" "optional (or Claude Code)" "Download from https://claude.ai/download" }

# Claude Code
if (Get-Cmd "claude") { Add-Result "Claude Code" "OK" ((claude --version) 2>$null) "optional (or Claude Desktop)" "" }
else { Add-Result "Claude Code" "OPTIONAL" "-" "optional (or Claude Desktop)" "See https://claude.ai/download (Claude Code)" }

# MCP entry in Claude Desktop config
# Classic installer: %APPDATA%\Claude. Microsoft Store (MSIX) install: %LOCALAPPDATA%\Packages\Claude_*\LocalCache\Roaming\Claude
$cfgCandidates = @()
if ($env:APPDATA) { $cfgCandidates += (Join-Path $env:APPDATA "Claude\claude_desktop_config.json") }
if ($env:LOCALAPPDATA -and (Test-Path (Join-Path $env:LOCALAPPDATA "Packages"))) {
    $cfgCandidates += Get-ChildItem (Join-Path $env:LOCALAPPDATA "Packages") -Directory -Filter "*Claude*" -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName "LocalCache\Roaming\Claude\claude_desktop_config.json" }
}
# Newer Windows builds: %LOCALAPPDATA%\Claude-Data\<profile>\claude_desktop_config.json
if ($env:LOCALAPPDATA -and (Test-Path (Join-Path $env:LOCALAPPDATA "Claude-Data"))) {
    $cfgCandidates += Get-ChildItem (Join-Path $env:LOCALAPPDATA "Claude-Data") -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName "claude_desktop_config.json" }
}
$cfg = $cfgCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if ($cfg) {
    $txt = Get-Content $cfg -Raw
    if ($txt -match "powerbi-modeling-mcp") { Add-Result "Power BI Modeling MCP (Claude Desktop)" "OK" "configured" "for model edits" "" }
    else { Add-Result "Power BI Modeling MCP (Claude Desktop)" "TODO" "not configured" "for model edits" "Add the mcpServers entry (KICKSTART Stage 0.6)" }
} else { Add-Result "Power BI Modeling MCP (Claude Desktop)" "TODO" "no config file" "for model edits" "Open Claude Desktop once, then KICKSTART Stage 0.6" }

# ---------------------------------------------------------------- report
Write-Host ($results | Format-Table -AutoSize Item, Status, Found, Need | Out-String -Width 200)

$lines = @("# Setup check", "", "Generated by tools/check_env.ps1 on $(Get-Date -Format 'yyyy-MM-dd HH:mm').", "",
           "| Item | Status | Found | Need |", "|---|---|---|---|")
foreach ($r in $results) { $lines += "| $($r.Item) | $($r.Status) | $($r.Found) | $($r.Need) |" }
$reportDir = Split-Path $Report -Parent
if ($reportDir -and (Test-Path $reportDir)) {
    $lines | Set-Content -Path $Report -Encoding UTF8
    Write-Host "Saved report: $Report"
}

$missing = $results | Where-Object { $_.Status -in @("MISSING", "OLD", "LOW") -and $_.Fix }
if (-not $missing) {
    Write-Host ""
    Write-Host "All required tools are present. Next: unlock the kit (see README, 'Start a new project')." -ForegroundColor Green
    exit 0
}

if ($CheckOnly) {
    Write-Host ""
    Write-Host "Missing or outdated items are listed above. Run again without -CheckOnly to install them." -ForegroundColor Yellow
    exit 1
}

# ---------------------------------------------------------------- installs (ask first)
Write-Host ""
foreach ($m in $missing) {
    $fix = $m.Fix
    if ($fix -like "winget:*") {
        $id = $fix.Substring(7)
        if (-not (Get-Cmd "winget")) { Write-Host "Cannot install $($m.Item): winget is missing." -ForegroundColor Yellow; continue }
        $ans = Read-Host "Install $($m.Item) with winget ($id)? [y/N]"
        if ($ans -match '^(y|yes)$') {
            winget install --id $id -e --accept-package-agreements --accept-source-agreements
        }
    } elseif ($fix -like "pip:*") {
        $pkg = $fix.Substring(4)
        $ans = Read-Host "Install Python package $pkg with pip? [y/N]"
        if ($ans -match '^(y|yes)$') { & $pyPkg -m pip install $pkg }
    } else {
        Write-Host "$($m.Item): $fix" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "Close this window, open a NEW PowerShell window (so PATH updates), and run the check again." -ForegroundColor Cyan
exit 1
