@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || python -m venv .venv || goto fail
)
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-studio.txt || goto fail
.venv\Scripts\python.exe model_setup.py --multimodal --studio --extended || goto fail
echo ok >.venv\installed-40.flag
echo Installation complete. Run START_WINDOWS.bat or restart the server.
pause
exit /b 0
:fail
echo Check the internet connection, available disk space and Python 3.12 installation.
pause
exit /b 1
