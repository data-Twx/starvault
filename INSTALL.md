# StarVault — guide d'installation et d'exploitation

StarVault est un annuaire des dépôts GitHub publics dépassant le seuil configuré (20 000 étoiles par défaut). La version recommandée fonctionne dans un conteneur Docker : Apache sert le site et l'API Flask via mod_wsgi, SQLite conserve les données, cron lance la synchronisation.

## 1. Prérequis

- Docker Engine récent et Docker Compose v2 (commande `docker compose`).
- Linux : installez Docker Engine et le plugin Compose depuis la documentation officielle de votre distribution. Vérifiez avec `docker --version` et `docker compose version`.
- Windows : installez Docker Desktop, activez le moteur WSL 2 si proposé, puis utilisez PowerShell, Windows Terminal ou un terminal WSL dans le dossier du projet.
- macOS : installez Docker Desktop pour votre processeur (Apple Silicon ou Intel) et démarrez-le.
- Au premier démarrage, accès réseau à GitHub et environ 2 Go d'espace libre pour construire l'image. L'utilisateur qui exécute Compose doit pouvoir écrire dans `data/`.

## 2. Token GitHub (recommandé)

La collecte anonyme est soumise à une limite API basse. Créez un Personal Access Token depuis les paramètres GitHub, section **Developer settings → Personal access tokens**. Un token à permissions minimales sans accès aux dépôts privés suffit pour l'API de recherche publique. N'accordez aucun accès privé ou d'écriture inutile. Copiez le token ; traitez-le comme un secret et ne le publiez pas.

## 3. Installation Docker

1. Placez tous les fichiers du projet dans un même dossier et ouvrez un terminal à cet endroit.
2. Créez la configuration :
   ```sh
   cp .env.example .env
   ```
   Sous PowerShell : `Copy-Item .env.example .env`.
3. Ouvrez `.env` et ajoutez le token après `GITHUB_TOKEN=`. Les valeurs par défaut sont `HOST_PORT=8080`, `MIN_STARS=20000`, `UPDATE_CRON=0 3 * * *`, `TZ=Europe/Paris` et `UPDATE_ON_START=1`. Adaptez `TZ` au fuseau IANA de votre région. Gardez `.env` privé.
4. Construisez et démarrez :
   ```sh
   docker compose up -d --build
   ```
5. Ouvrez [http://localhost:8080](http://localhost:8080). Pour changer le port hôte, modifiez `HOST_PORT` dans `.env`, puis recréez le conteneur.

Au démarrage, une base SQLite vide est initialisée. Si `UPDATE_ON_START=1`, la première collecte est lancée en arrière-plan ; elle peut durer plusieurs minutes. Les mises à jour quotidiennes suivent `UPDATE_CRON`.

## 4. Vérification, logs et mise à jour manuelle

- État du conteneur et healthcheck : `docker compose ps`.
- Vérification HTTP : `curl -fsS http://localhost:8080/api/health`. Une réponse JSON `{"status":"ok"}` indique que l'API et la base répondent.
- Logs : `docker compose logs -f starvault`. Quittez le suivi avec Ctrl+C.
- Journal de collecte : `docker compose exec starvault tail -n 100 /data/update.log`.
- Lancer une synchronisation manuelle :
  ```sh
  docker compose exec starvault su -s /bin/bash www-data -c 'cd /srv/starvault && python -m app.updater'
  ```

## 5. Sauvegarder et restaurer SQLite

La base et les journaux sont conservés dans le dossier hôte `data/`. Pour une sauvegarde cohérente, interrompez brièvement le service, copiez la base, puis relancez :

```sh
docker compose stop starvault
mkdir -p backups
cp data/starvault.db "backups/starvault-$(date +%F).db"
docker compose start starvault
```

Pour restaurer, arrêtez d'abord le service, copiez la sauvegarde à l'emplacement `data/starvault.db`, puis redémarrez :

```sh
docker compose stop starvault
cp backups/starvault-AAAA-MM-JJ.db data/starvault.db
docker compose start starvault
```

Sous Windows, effectuez la copie avec l'Explorateur ou `Copy-Item` quand le service est arrêté. Ne copiez pas seulement le fichier pendant une écriture SQLite en cours.

## 6. Mettre à jour l'application

Sauvegardez `data/starvault.db`, récupérez les nouveaux fichiers du projet en préservant `.env` et `data/`, puis reconstruisez :

```sh
docker compose up -d --build
```

Consultez ensuite `docker compose logs -f starvault` et testez `/api/health`. Les changements de schéma doivent être compatibles avec la base existante ; gardez une sauvegarde antérieure à chaque déploiement.

## 7. Production derrière HTTPS / reverse proxy

1. Réservez un nom de domaine et faites pointer son enregistrement DNS A/AAAA vers le serveur. Ouvrez uniquement les ports 80 et 443 au public.
2. Sur le serveur, gardez l'application accessible seulement depuis le proxy : dans `docker-compose.yml`, modifiez la publication en `127.0.0.1:${HOST_PORT:-8080}:80` (Compose utilise sinon `0.0.0.0`) et gardez `HOST_PORT=8080` dans `.env`. Ne publiez pas directement le port applicatif sur Internet.
3. Configurez Caddy ou nginx pour transférer le domaine vers `http://127.0.0.1:8080`, transmettre les en-têtes `Host`, `X-Real-IP`, `X-Forwarded-For` et `X-Forwarded-Proto`, et émettre automatiquement un certificat Let's Encrypt. Caddy peut gérer automatiquement HTTPS à partir d'un `Caddyfile` tel que :
   ```caddy
   starvault.example.org {
       reverse_proxy 127.0.0.1:8080
   }
   ```
   Avec nginx, configurez un serveur HTTP redirigeant vers HTTPS et un serveur TLS utilisant des certificats certbot, puis `proxy_pass http://127.0.0.1:8080;` et les en-têtes proxy usuels.
4. Remplacez `starvault.example.org` par votre vrai domaine, vérifiez le DNS, le renouvellement des certificats et l'accès HTTPS. Conservez le token seulement dans `.env` avec permissions restreintes (`chmod 600 .env`) et prévoyez sauvegardes hors machine.

Le proxy TLS et la sécurité opérationnelle (pare-feu, mises à jour OS, sauvegardes, surveillance) restent à administrer par l'exploitant.

## 8. Installation sans Docker (Debian / Ubuntu)

Cette procédure installe Apache, mod_wsgi, SQLite et cron sur l'hôte. Les commandes d'administration nécessitent `sudo`.

1. Installer les paquets et Python :
   ```sh
   sudo apt update
   sudo apt install -y apache2 libapache2-mod-wsgi-py3 python3-venv sqlite3 cron gcc
   sudo systemctl enable --now apache2 cron
   ```
2. Copier le projet vers `/srv/starvault`, créer les répertoires de données et droits :
   ```sh
   sudo install -d -o www-data -g www-data /srv/starvault/data
   sudo cp -a app web /srv/starvault/
   sudo cp requirements.txt /srv/starvault/
   ```
3. Installer l'environnement virtuel et dépendances (une version Python compatible avec Flask 3 est requise) :
   ```sh
   cd /srv/starvault
   sudo python3 -m venv .venv
   sudo .venv/bin/pip install -r requirements.txt mod_wsgi
   ```
4. Créer `/srv/starvault/app/.env.runtime` au format shell export, lisible par Apache, par exemple :
   ```sh
   sudo tee /srv/starvault/app/.env.runtime >/dev/null <<'ENV'
   export DATA_DIR=/srv/starvault/data
   export GITHUB_TOKEN=REMPLACER_PAR_VOTRE_TOKEN
   export MIN_STARS=20000
   export PYTHONPATH=/srv/starvault
   export TZ=Europe/Paris
   ENV
   sudo chown www-data:www-data /srv/starvault/app/.env.runtime
   sudo chmod 640 /srv/starvault/app/.env.runtime
   ```
5. Modifiez `/srv/starvault/app/wsgi.py` pour remplacer `/srv/starvault` déjà utilisé comme chemin de l'application (c'est le chemin attendu). Créez un VirtualHost Apache équivalent à `docker/apache/starvault.conf`, avec `WSGIScriptAlias /api /srv/starvault/app/wsgi.py`, `WSGIDaemonProcess starvault processes=1 threads=4 python-path=/srv/starvault:/srv/starvault/.venv/lib/python3/dist-packages` (adaptez le chemin du venv) et `DocumentRoot /srv/starvault/web`. Le module mod_wsgi fourni par Debian est lié au Python système ; en pratique installez Flask et requests dans l'environnement système ou créez un venv compatible avec le mod_wsgi système. Activez les modules et le site :
   ```sh
   sudo a2enmod wsgi headers deflate expires rewrite remoteip
   sudo a2ensite starvault.conf
   sudo apache2ctl configtest && sudo systemctl reload apache2
   ```
   Copiez également les en-têtes de sécurité de la configuration Apache du projet. L'API `/api/health` doit répondre en local.
6. Initialisez la base et installez une tâche cron quotidienne (adaptez le chemin Python si vous avez retenu le Python système) :
   ```sh
   sudo -u www-data env DATA_DIR=/srv/starvault/data MIN_STARS=20000 PYTHONPATH=/srv/starvault /srv/starvault/.venv/bin/python -c 'from app.db import init; init()'
   ```
   Créez `/etc/cron.d/starvault` avec un champ utilisateur et cette ligne (remplacez l'horaire si besoin) :
   ```cron
   0 3 * * * www-data . /srv/starvault/app/.env.runtime && cd /srv/starvault && /srv/starvault/.venv/bin/python -m app.updater >> /srv/starvault/data/update.log 2>&1
   ```
   Vérifiez les permissions de `/etc/cron.d/starvault` (`0644`) et redémarrez cron.
7. La synchronisation initiale se lance avec :
   ```sh
   sudo -u www-data sh -c 'cd /srv/starvault && . app/.env.runtime && .venv/bin/python -m app.updater'
   ```

L'installation native demande d'ajuster avec soin les versions Python de mod_wsgi et du venv ; si ce couplage n'est pas maîtrisé, privilégiez Docker.

## 9. Dépannage

- **Healthcheck en échec** : consultez `docker compose logs starvault`, vérifiez que le port est libre et que la base est accessible en écriture dans `data/`.
- **Aucun dépôt affiché** : vérifiez `GITHUB_TOKEN`, le quota et `/data/update.log`. Lancez la mise à jour manuelle ; la recherche GitHub peut prendre un certain temps.
- **HTTP 403 / quota** : ajoutez un token valide dans `.env`, puis recréez le service avec `docker compose up -d` ; le collecteur attend et réessaie en cas de limite.
- **Port déjà utilisé** : changez `HOST_PORT` dans `.env`, puis exécutez `docker compose up -d`.
- **Permission refusée dans `data/`** : assurez-vous que le dossier est inscriptible par Docker ; en environnement Linux, vérifiez les UID et permissions du dossier.
- **Configuration Apache invalide** : `docker compose exec starvault apache2ctl configtest`; vérifiez ensuite les journaux.
- **Reconstruction propre** : `docker compose down` puis `docker compose up -d --build`. Ne supprimez pas le répertoire `data/` si vous souhaitez garder la base.

## 10. Désinstallation

Pour arrêter et supprimer le conteneur/réseau sans effacer les données :

```sh
docker compose down
```

Pour supprimer aussi l'image construite : `docker image rm starvault-starvault`. Pour une suppression définitive des données, après sauvegarde, supprimez explicitement le dossier `data/` et le fichier `.env` (ce dernier contient le secret). La désinstallation native consiste à désactiver le site Apache et la tâche cron, puis supprimer `/srv/starvault` ; désinstallez les paquets uniquement s'ils ne sont pas utilisés par d'autres services.
