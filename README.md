# starvault
StarVault - annuaire des dépôts GitHub à +20 000 étoiles (Flask, SQLite, Apache/Waitress, Docker, Windows 11)

# Installer StarVault sous Windows 11

## Prérequis

Installez Python 3.12 (64 bits) depuis [python.org](https://www.python.org/downloads/windows/) en cochant **Add python.exe to PATH**, ou avec `winget install Python.Python.3.12`. Le script essaie d’abord `py -3`, puis `python`. Une connexion Internet est nécessaire pour la collecte GitHub et l’installation des bibliothèques.

## Télécharger et installer

1. Téléchargez `starvault-windows.zip`, puis choisissez **Extraire tout…** dans l’Explorateur (ne démarrez pas depuis l’intérieur de l’archive).
2. Dans l’explorateur, ouvrez le dossier extrait. Cliquez la barre d’adresse, tapez `powershell` et appuyez sur Entrée pour ouvrir PowerShell dans ce dossier.
3. Exécutez ` .\install.bat` (ou double-cliquez `install.bat`). Le script crée `.venv`, installe les dépendances et crée `.env` à partir de `.env.example`.
4. Modifiez `.env` dans le Bloc-notes. Renseignez `GITHUB_TOKEN` avec un jeton GitHub personnel (token classique/public read-only, sans droits d’écriture ; optionnel mais vivement conseillé pour augmenter le quota API). Gardez le token secret et ne le partagez pas. Les paramètres utiles : `PORT=8080`, `HOST=127.0.0.1`, `DATA_DIR=./data`, `MIN_STARS=20000`, `UPDATE_INTERVAL_HOURS=24`.
5. Lancez `start.bat`. Le navigateur s’ouvre sur **http://localhost:8080**; gardez la fenêtre de console ouverte tant que vous utilisez StarVault. L’application et les fichiers web sont servis ensemble par Waitress, la base SQLite est `data\starvault.db`.

## Accès réseau et pare-feu

Par défaut, l’application n’écoute que sur la machine locale (`127.0.0.1`) : aucune règle de pare-feu n’est requise pour cet accès. Pour l’ouvrir sur le réseau local, changez `HOST=0.0.0.0` dans `.env`, créez une règle entrante TCP pour le port choisi (8080 par défaut) dans le Pare-feu Windows, et accédez à `http://ADRESSE-IP-DU-PC:8080`. Ne publiez pas directement ce serveur sur Internet ; utilisez un proxy TLS correctement configuré si nécessaire.

## Démarrage automatique et mise à jour

- Pour démarrer à chaque ouverture de session Windows : lancez `install_service.ps1` avec PowerShell dans le dossier extrait. Si la stratégie l’interdit, lancez temporairement `powershell -ExecutionPolicy Bypass -File .\install_service.ps1`. Cela crée une tâche planifiée Windows nommée **StarVault**, sans NSSM. Elle s’exécute à la prochaine ouverture de session. L’application s’écoute à l’adresse `HOST` définie dans `.env`; ce lancement sans console ne force pas l’ouverture du navigateur.
- Une base vide déclenche une première collecte automatiquement au lancement. Les suivantes sont programmées toutes les `UPDATE_INTERVAL_HOURS` heures (24 par défaut), tant que l’application est en cours d’exécution. La collecte interroge l’API GitHub.
- Pour lancer une collecte manuelle, utilisez `update.bat`.

## Sauvegarde et désinstallation

Arrêtez StarVault avant de copier `data\starvault.db` (et, si présents, `starvault.db-wal` et `starvault.db-shm`) vers un emplacement de sauvegarde. Ne synchronisez pas la base en cours d’écriture.

`uninstall.bat` supprime la tâche planifiée et l’environnement `.venv`, mais **préserve** `data\` et `.env`. Supprimez-les manuellement uniquement si vous voulez effacer la base et la configuration.

## Dépannage

- **Python introuvable** : réinstallez Python 3.12 en activant PATH, ouvrez un nouveau terminal puis relancez `install.bat`.
- **Port occupé** : changez `PORT` dans `.env`, puis ouvrez l’URL correspondante. Le script `start.bat` ouvre par défaut le port 8080 ; après changement ouvrez manuellement `http://localhost:PORT`.
- **Échec d’installation pip** : vérifiez Internet, la date/heure Windows et relancez `install.bat`.
- **Collecte en erreur / quota** : vérifiez le token GitHub dans `.env` et relancez `update.bat`. Les journaux et détails d’erreur apparaissent dans la console ou dans l’historique de la tâche planifiée.
- **Page vide / base absente** : laissez la collecte initiale terminer puis actualisez la page. SQLite se trouve dans `data\starvault.db`.
- **Tâche non créée** : vérifiez l’exécution de PowerShell et les permissions de tâche planifiée ; lancez le script dans PowerShell avec `-ExecutionPolicy Bypass` si nécessaire.

## Docker Desktop (facultatif)

Le fichier `docker-compose.yml` et le `Dockerfile` originaux sont conservés pour Docker Desktop. Copiez `.env.example` en `.env`, configurez le token si nécessaire, puis exécutez `docker compose up --build -d`. Les données persistantes restent dans `data\` sur l’hôte. Le mode conseillé et le plus simple sous Windows reste `install.bat` + Waitress. Une configuration indicative Apache Lounge est fournie dans `apache-lounge-starvault.conf` pour servir de reverse proxy vers `127.0.0.1:8080`; Apache n’est pas requis.

