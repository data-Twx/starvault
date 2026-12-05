@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
echo === Installation de StarVault ===
where py >nul 2>nul
if not errorlevel 1 (
  py -3 --version
  if errorlevel 1 goto no_python
  py -3 -m venv .venv
) else (
  where python >nul 2>nul
  if errorlevel 1 goto no_python
  python --version
  if errorlevel 1 goto no_python
  python -m venv .venv
)
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
if not exist .env copy .env.example .env >nul
if errorlevel 1 goto failed
echo.
echo Installation terminee. Configurez GITHUB_TOKEN dans .env, puis lancez start.bat.
pause
exit /b 0
:no_python
echo Python 3 est introuvable. Installez Python 3.12 depuis python.org ou winget.
pause
exit /b 1
:failed
echo Echec de l'installation. Consultez les messages ci-dessus.
pause
exit /b 1
