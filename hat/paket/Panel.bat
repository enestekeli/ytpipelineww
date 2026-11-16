@echo off
rem Kontrol panelini baslatir ve tarayicida acar (http://127.0.0.1:8765)
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 hat\panel\sunucu.py) else (python hat\panel\sunucu.py)
pause
