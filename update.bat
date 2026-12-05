@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist .venv\Scripts\python.exe (
  echo Environnement absent. Lancez d'abord install.bat.
  pause
  exit /b 1
)
.venv\Scripts\python.exe update.py
if errorlevel 1 echo La collecte a echoue. Consultez les erreurs ci-dessus.
pause
