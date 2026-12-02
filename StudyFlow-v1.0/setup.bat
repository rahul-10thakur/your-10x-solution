@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m app.seed
if errorlevel 1 goto fail
echo Setup completed. Double-click run.bat next.
pause
exit /b 0
:fail
echo Setup failed. Check Python 3.11 and the error above.
pause
exit /b 1
