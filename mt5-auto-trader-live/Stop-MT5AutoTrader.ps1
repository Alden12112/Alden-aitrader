$ErrorActionPreference = "Stop"
$PackageDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Stop = Join-Path $PackageDir "STOP"
$PidFile = Join-Path $PackageDir "bot.pid"

Set-Content -Path $Stop -Value "stop requested at $(Get-Date -Format o)" -Encoding UTF8

$Processes = Get-CimInstance Win32_Process -Filter "name = 'python.exe' or name = 'pythonw.exe' or name = 'py.exe'" |
  Where-Object { $_.CommandLine -like "*$PackageDir*mt5_auto_trader.py*" }

foreach ($Process in $Processes) {
  Stop-Process -Id $Process.ProcessId -Force
}

if (Test-Path $PidFile) {
  Remove-Item $PidFile -Force
}

Write-Host "MT5 auto trader stopped. Processes stopped: $(@($Processes).Count)"
