@echo off
setlocal
cd /d "%~dp0"

if exist "%~dp0JeverationStudio.exe" (
    start "" "%~dp0JeverationStudio.exe" %*
    exit /b 0
)

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0app_ui.py" %*
    exit /b %ERRORLEVEL%
)

where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py -3.12 "%~dp0setup_ui.py" %*
    exit /b %ERRORLEVEL%
)

python "%~dp0setup_ui.py" %*
exit /b %ERRORLEVEL%
