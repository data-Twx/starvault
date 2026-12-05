"""Serveur StarVault tout-en-un, compatible Windows 11."""
import logging
import os
import threading
from pathlib import Path
from dotenv import load_dotenv
from waitress import serve

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
load_dotenv(ROOT / ".env", encoding="utf-8")
os.environ.setdefault("DATA_DIR", "./data")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
LOG = logging.getLogger("starvault.server")


def start_scheduler():
    """Collecte au premier lancement si vide, puis selon l'intervalle configuré."""
    from app.db import connect, init
    from app.updater import main as update
    try:
        interval = max(1, int(os.environ.get("UPDATE_INTERVAL_HOURS", "24"))) * 3600
    except ValueError:
        interval = 24 * 3600
        LOG.warning("UPDATE_INTERVAL_HOURS invalide; utilisation de 24 heures")
    init()
    with connect() as conn:
        empty = conn.execute("SELECT COUNT(*) FROM repos").fetchone()[0] == 0

    def worker():
        if empty:
            LOG.info("Base vide : démarrage de la collecte initiale")
            try:
                update()
            except Exception:
                LOG.exception("Échec de la collecte initiale")
        while True:
            threading.Event().wait(interval)
            try:
                LOG.info("Collecte périodique démarrée")
                update()
            except Exception:
                LOG.exception("Échec de la collecte périodique")

    threading.Thread(target=worker, name="starvault-updater", daemon=True).start()


if __name__ == "__main__":
    from app.api import app
    start_scheduler()
    host = os.environ.get("HOST", "127.0.0.1")
    try:
        port = int(os.environ.get("PORT", "8080"))
    except ValueError:
        raise SystemExit("PORT doit être un nombre")
    LOG.info("StarVault disponible sur http://%s:%s", host, port)
    serve(app, host=host, port=port, threads=8, url_scheme="http")
