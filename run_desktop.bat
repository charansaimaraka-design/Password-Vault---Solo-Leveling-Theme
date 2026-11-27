@echo off
cd /d "%~dp0"
py -m pip install -r requirements-desktop.txt
if errorlevel 1 goto end
py desktop.py
:end
pause
