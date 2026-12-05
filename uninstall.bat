@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
schtasks /Delete /TN StarVault /F >nul 2>nul
if exist .venv rmdir /s /q .venv
echo Environnement Python supprime. Les donnees dans data\ et votre fichier .env sont conserves.
echo Pour effacer aussi ces donnees, supprimez manuellement data\ et .env.
pause
