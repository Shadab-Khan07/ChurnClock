@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv
  if errorlevel 1 goto fail
)
if not exist .venv\cc_ready (
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto fail
  echo ready>.venv\cc_ready
)
.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost --server.headless false
if errorlevel 1 goto fail
exit /b
:fail
echo Check Python 3.12, the Python launcher and your internet connection. See README.md.
pause
