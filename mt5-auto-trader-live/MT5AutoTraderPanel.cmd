@echo off
cd /d "%~dp0"
if exist "C:\python\pythonw.exe" (
  "C:\python\pythonw.exe" "%~dp0Launch-MT5LivePanel.py"
) else (
  pyw.exe -3 "%~dp0Launch-MT5LivePanel.py"
)
