@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto failed
call npm --prefix frontend ci
if errorlevel 1 goto failed
call npm --prefix frontend run build
if errorlevel 1 goto failed
echo Setup complete. Open Launch Lab.bat.
exit /b 0
:failed
echo Setup failed. Review the error above. Existing research environments were not selected.
pause
exit /b 1
