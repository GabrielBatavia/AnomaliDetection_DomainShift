$env:PYTHONPATH = Join-Path $PSScriptRoot '..\bridge'
& (Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe') -m lab_bridge @args
exit $LASTEXITCODE
