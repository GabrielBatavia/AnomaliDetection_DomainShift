@echo off
setlocal
set "PYTHONPATH=%~dp0..\bridge"
"%~dp0..\.venv\Scripts\python.exe" -m lab_bridge %*
