@echo off
echo ============================================
echo   ATTITUDE SYSTEM - Sincronizacao GitHub
echo ============================================
echo.

cd /d "%~dp0"

echo [1/3] Coletando dados...
python collector/get_routes.py

echo.
echo [2/3] Enviando para GitHub...
git add data/routes_latest.json
git commit -m "Update routes %date% %time%"
git push

echo.
echo [3/3] Concluido!
echo O Cloud atualiza em ~1 minuto.
echo.
pause
