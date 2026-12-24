@echo off
title ATTITUDE DASHBOARD
cd /d "%~dp0"
python -m streamlit run dashboard/app.py
pause
