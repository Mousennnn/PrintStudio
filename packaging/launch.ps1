$project = Split-Path $PSScriptRoot -Parent
& "$project\.venv\Scripts\python.exe" "$project\main.py" @args
exit $LASTEXITCODE
