# Enregistre StarVault au démarrage de la session Windows de l'utilisateur courant.
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path $PSScriptRoot).Path
$Python = Join-Path $Root ".venv\Scripts\pythonw.exe"
$Serve = Join-Path $Root "serve.py"
if (-not (Test-Path $Python)) { throw "Environnement absent. Exécutez d'abord install.bat." }
$TaskAction = "`"$Python`" `"$Serve`""
schtasks.exe /Create /SC ONLOGON /TN "StarVault" /TR $TaskAction /F
if ($LASTEXITCODE -ne 0) { throw "Échec de création de la tâche planifiée." }
Write-Host "Tâche StarVault créée pour la prochaine ouverture de session."
