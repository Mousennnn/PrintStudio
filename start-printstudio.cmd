@echo off
setlocal DisableDelayedExpansion
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" -B -c "pass" >nul 2>&1
    if not errorlevel 1 goto project_python
)
if defined CONDA_PREFIX if exist "%CONDA_PREFIX%\python.exe" goto active_python
where py.exe >nul 2>&1
if not errorlevel 1 goto py_launcher
if defined CONDA_EXE for %%I in ("%CONDA_EXE%") do if exist "%%~dpI..\python.exe" (
    "%%~dpI..\python.exe" -B "%~dp0scripts\launch.py" %*
    goto finish
)
for %%I in (python.exe) do if not "%%~$PATH:I"=="" (
    "%%~$PATH:I" -B "%~dp0scripts\launch.py" %*
    goto finish
)
>&2 echo Print Studio could not find Python. Install Python 3.11 or later or open Anaconda Prompt.
if "%~1"=="" pause
exit /b 1

:project_python
"%~dp0.venv\Scripts\python.exe" -B "%~dp0scripts\launch.py" %*
goto finish

:active_python
"%CONDA_PREFIX%\python.exe" -B "%~dp0scripts\launch.py" %*
goto finish

:py_launcher
py -3 -B "%~dp0scripts\launch.py" %*

:finish
set "studio_status=%errorlevel%"
if not "%studio_status%"=="0" if "%~1"=="" pause
exit /b %studio_status%
