# StarVault

StarVault est un annuaire de dépôts GitHub ayant **20 000 étoiles ou plus**, organisés par thèmes. Parcourez et recherchez les dépôts, puis profitez de fonctions ludiques : dépôt aléatoire, étoiles filantes et ciel animé. Les données sont mises à jour automatiquement depuis GitHub.

## Technologies

- Python avec Flask et Waitress
- SQLite
- HTML et JavaScript

## Installation rapide — Windows 11

1. Installez **Python 3.12** (64 bits), en activant l’ajout de Python au `PATH`.
2. Téléchargez l’archive StarVault et extrayez le ZIP dans un dossier.
3. Lancez `install.bat` pour créer l’environnement Python et installer les dépendances.
4. Renseignez `GITHUB_TOKEN` dans le fichier `.env` créé à la racine. Un token GitHub personnel en lecture seule est recommandé pour augmenter le quota de l’API.
5. Lancez `start.bat`, puis ouvrez [http://localhost:8080](http://localhost:8080).

Pour la procédure détaillée, les options d’accès réseau, le démarrage automatique, les sauvegardes et le dépannage, consultez [INSTALL_WINDOWS.md](INSTALL_WINDOWS.md).

## Scripts Windows

- `install.bat` — installe les dépendances et crée `.env` à partir de `.env.example`.
- `start.bat` — démarre l’application avec Waitress.
- `update.bat` — lance une mise à jour manuelle des dépôts.
- `install_service.ps1` — configure une tâche planifiée Windows pour démarrer StarVault à l’ouverture de session.
- `uninstall.bat` — retire la tâche planifiée et l’environnement virtuel; les données et `.env` sont conservés.

La collecte initiale démarre automatiquement si la base est vide. Ensuite, la mise à jour automatique s’effectue toutes les **24 heures par défaut**, tant que l’application est en cours d’exécution.

## Configuration `.env`

Les principales variables disponibles sont :

| Variable | Valeur par défaut | Rôle |
|---|---:|---|
| `PORT` | `8080` | Port HTTP de l’application |
| `HOST` | `127.0.0.1` | Adresse d’écoute (accès local par défaut) |
| `DATA_DIR` | `./data` | Dossier des données, dont la base SQLite |
| `MIN_STARS` | `20000` | Seuil minimal d’étoiles pour les dépôts |
| `UPDATE_INTERVAL_HOURS` | `24` | Intervalle entre les mises à jour automatiques, en heures |
| `GITHUB_TOKEN` | *(vide)* | Token GitHub facultatif, conseillé pour le quota API |

## Docker (facultatif)

Docker est également disponible via `Dockerfile` et `docker-compose.yml`. Sous Windows, l’installation avec `install.bat` et Waitress est la voie rapide recommandée. Consultez [INSTALL_WINDOWS.md](INSTALL_WINDOWS.md) pour les instructions Docker Desktop.

## Sécurité

**Ne commitez jamais `.env` ni votre token GitHub.** Gardez le token secret et ne le partagez pas. Le `.gitignore` du projet exclut `.env` et les fichiers de données locaux.
