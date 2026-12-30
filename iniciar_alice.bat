@echo off
setlocal
chcp 65001 >nul
set "PYTHONNOUSERSITE=1"
cd /d "%~dp0"
"%~dp0.venv\Scripts\python.exe" alice_server.py
if errorlevel 1 pause
