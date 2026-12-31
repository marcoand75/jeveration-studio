<#
.SYNOPSIS
    Windows System Tray helper for Jeveration Studio.
.DESCRIPTION
    Displays a minimal NotifyIcon while the Studio desktop window is running,
    allowing quick access to Studio, Gallery, Logs, and shutdown.
#>
param(
    [string]$Url = "http://127.0.0.1:8077",
    [string]$Root = "",
    [int]$HostPid = 0
)

$ErrorActionPreference = "SilentlyContinue"
if (-not $Root) { $Root = Split-Path -Parent $PSScriptRoot }

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$ctx = New-Object System.Windows.Forms.ApplicationContext
$ni = New-Object System.Windows.Forms.NotifyIcon
$ni.Text = "Jeveration Studio"

$icoPath = Join-Path $Root "ui\web\icon.ico"
if (Test-Path $icoPath) {
    $ni.Icon = New-Object System.Drawing.Icon($icoPath)
} else {
    $ni.Icon = [System.Drawing.SystemIcons]::Application
}
$ni.Visible = $true

$menu = New-Object System.Windows.Forms.ContextMenuStrip

$miOpen = $menu.Items.Add("Open Jeveration Studio")
$miOpen.Add_Click({ Start-Process "$Url/?tab=studio" })

$miDocs = $menu.Items.Add("OpenAPI /docs")
$miDocs.Add_Click({ Start-Process "$Url/docs" })

$miGal = $menu.Items.Add("Open Gallery Folder")
$miGal.Add_Click({
    $d = Join-Path $Root "gallery"
    if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force $d | Out-Null }
    Start-Process explorer.exe $d
})

$miLogs = $menu.Items.Add("Open Logs Folder")
$miLogs.Add_Click({
    $d = Join-Path $Root "logs"
    if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force $d | Out-Null }
    Start-Process explorer.exe $d
})

$menu.Items.Add("-") | Out-Null

$miExit = $menu.Items.Add("Exit Tray")
$miExit.Add_Click({
    $ni.Visible = $false
    $ni.Dispose()
    $ctx.ExitThread()
})

$ni.ContextMenuStrip = $menu
$ni.Add_DoubleClick({ Start-Process "$Url/?tab=studio" })

if ($HostPid -gt 0) {
    $timer = New-Object System.Windows.Forms.Timer
    $timer.Interval = 2500
    $timer.Add_Tick({
        $alive = Get-Process -Id $HostPid -ErrorAction SilentlyContinue
        if (-not $alive) {
            $timer.Stop()
            $ni.Visible = $false
            $ni.Dispose()
            $ctx.ExitThread()
        }
    })
    $timer.Start()
}

[System.Windows.Forms.Application]::Run($ctx)
