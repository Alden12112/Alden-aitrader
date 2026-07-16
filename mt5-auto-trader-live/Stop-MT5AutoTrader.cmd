@echo off
cd /d "%~dp0"
powershell.exe -ExecutionPolicy Bypass -File "%~dp0Stop-MT5AutoTrader.ps1"
pause
