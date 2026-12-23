# Captures the primary screen to docs\qa\<name>_<yyyy-MM-dd_HHmm>.png for Visual QA.
# Usage: show the report page full screen in Power BI Desktop, then run
#        .\tools\capture.ps1 -Name p1_executive
# Status: not yet tested on Windows.
param([Parameter(Mandatory = $true)][string]$Name, [int]$DelaySeconds = 3)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$outDir = Join-Path (Get-Location) "docs\qa"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
Write-Output "Capturing in $DelaySeconds seconds... switch to Power BI now."
Start-Sleep -Seconds $DelaySeconds
$bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
$file = Join-Path $outDir ("{0}_{1}.png" -f $Name, (Get-Date -Format "yyyy-MM-dd_HHmm"))
$bmp.Save($file, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
Write-Output "Saved $file"
