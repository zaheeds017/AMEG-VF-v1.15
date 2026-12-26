@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || python -m venv .venv || goto fail
)
if not exist ".venv\installed-31.flag" (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
  echo ok >.venv\installed-31.flag
)
.venv\Scripts\python.exe run.py
if errorlevel 1 goto fail
exit /b
:fail
echo Setup failed. Check Python 3.12 64-bit, first-install internet access and README.md.
pause
exit /b 1
