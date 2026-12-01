param([switch]$Stop, [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$labRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$pythonPath = Join-Path $labRoot '.venv\Scripts\python.exe'
$pidFile = Join-Path $labRoot 'runtime\lab_server.json'
$url = 'http://127.0.0.1:8421'
if ($Stop) {
    if (-not (Test-Path -LiteralPath $pidFile)) { Write-Host 'No Lab-owned service recorded.'; exit 0 }
    $owned = Get-Content -LiteralPath $pidFile -Raw | ConvertFrom-Json
    $process = Get-CimInstance Win32_Process -Filter "ProcessId=$($owned.pid)" -ErrorAction SilentlyContinue
    if ($process -and $process.CreationDate.ToUniversalTime().Ticks -eq $owned.createdTicks -and $process.CommandLine.Contains((Join-Path $labRoot 'scripts\server.py'))) {
        Stop-Process -Id $owned.pid
        Write-Host 'Stopped Lab service.'
    } else { Write-Host 'Recorded Lab process is absent or identity changed. No process stopped.' }
    Remove-Item -LiteralPath $pidFile
    exit 0
}
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Lab environment missing. Run Setup Lab.bat.' }
if (-not (Test-Path -LiteralPath (Join-Path $labRoot 'frontend\dist\index.html'))) { throw 'Frontend build missing. Run Setup Lab.bat.' }
$ready = $false
try {
    $health = Invoke-RestMethod "$url/api/health" -TimeoutSec 2
    $ready = $health.app_name -eq 'Lab' -and $health.db_path.StartsWith($labRoot, [StringComparison]::OrdinalIgnoreCase)
} catch { }
if (-not $ready) {
    if (Get-NetTCPConnection -LocalPort 8421 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 8421 is occupied by another service. Close it or investigate before launching Lab.' }
    $runtimeDir = Join-Path $labRoot 'runtime'
    New-Item -ItemType Directory -Force -Path $runtimeDir | Out-Null
    $serverScript = Join-Path $labRoot 'scripts\server.py'
    $process = Start-Process -FilePath $pythonPath -ArgumentList @('"' + $serverScript + '"') -WorkingDirectory $labRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimeDir 'server.stdout.log') -RedirectStandardError (Join-Path $runtimeDir 'server.stderr.log')
    $wmi = Get-CimInstance Win32_Process -Filter "ProcessId=$($process.Id)"
    @{ pid = $process.Id; createdTicks = $wmi.CreationDate.ToUniversalTime().Ticks } | ConvertTo-Json | Set-Content -LiteralPath $pidFile
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        Start-Sleep -Milliseconds 500
        if ($process.HasExited) { throw "Lab exited. Read runtime\server.stderr.log." }
        try { $health = Invoke-RestMethod "$url/api/health" -TimeoutSec 1; $ready = $health.app_name -eq 'Lab'; if ($ready) { break } } catch { }
    }
    if (-not $ready) { throw 'Lab did not become ready. Read runtime\server.stderr.log.' }
    $service = Get-CimInstance Win32_Process -Filter "ProcessId=$($health.server_pid)"
    @{ pid = $service.ProcessId; createdTicks = $service.CreationDate.ToUniversalTime().Ticks } | ConvertTo-Json | Set-Content -LiteralPath $pidFile
}
Write-Host "Lab is ready at $url"
if (-not $NoBrowser) { Start-Process $url }
