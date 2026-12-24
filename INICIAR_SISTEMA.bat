@echo off
title ATTITUDE SYSTEM
cd /d "%~dp0"
echo Iniciando coletor em loop...
start "Coletor" cmd /k "python collector/get_routes.py --loop"
timeout /t 3 >nul
echo Iniciando dashboard...
start "Dashboard" cmd /k "python -m streamlit run dashboard/app.py"
echo Sistema iniciado. Feche as janelas para parar.
pause
