$ErrorActionPreference = "Stop"
$PackageDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Bot = Join-Path $PackageDir "mt5_auto_trader.py"
$Stop = Join-Path $PackageDir "STOP"
$PidFile = Join-Path $PackageDir "bot.pid"

$Existing = Get-CimInstance Win32_Process -Filter "name = 'python.exe' or name = 'pythonw.exe' or name = 'py.exe'" |
  Where-Object { $_.CommandLine -like "*$PackageDir*mt5_auto_trader.py*" }

if ($Existing) {
  Write-Host "MT5 auto trader is already running:"
  $Existing | Select-Object ProcessId,Name,CommandLine | Format-Table -AutoSize
  return
}

if (Test-Path $Stop) {
  Remove-Item $Stop -Force
}

py -3 -c "import MetaTrader5" 2>$null
if ($LASTEXITCODE -ne 0) {
  Write-Host "Installing MetaTrader5 Python package..."
  py -3 -m pip install MetaTrader5
}

$Process = Start-Process -FilePath "py" -ArgumentList @("-3", $Bot) -WorkingDirectory $PackageDir -WindowStyle Hidden -PassThru
Set-Content -Path $PidFile -Value $Process.Id -Encoding UTF8
Write-Host "MT5 auto trader started. PID: $($Process.Id)"
