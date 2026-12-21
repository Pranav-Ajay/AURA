@echo off
title AURA Emotional Support Mini Robot
color 0B
cd /d "%~dp0\AURA_MAJOR_PROJECT"
if not exist "run_aura.py" cd /d "%~dp0"
python run_aura.py
pause
