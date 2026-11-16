@echo off
rem Kontrol panelini baslatir ve tarayicida acar (http://127.0.0.1:8765)
chcp 65001 >nul
cd /d "%~dp0"
".venv\Scripts\python.exe" hat\panel\sunucu.py
pause
