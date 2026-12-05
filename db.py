"""Accès SQLite centralisé ; la base persistante est configurée par DATA_DIR."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from dotenv import load_dotenv

# Charge le .env du projet avant de lire la configuration.
load_dotenv(Path(__file__).resolve().parent.parent / ".env", encoding="utf-8")

DATA_DIR = Path(os.environ.get("DATA_DIR", "./data")).expanduser()
DB_PATH = DATA_DIR / "starvault.db"


class ClosingConnection(sqlite3.Connection):
    """Connexion fermée même quand elle est utilisée avec l'instruction with."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=30, factory=ClosingConnection)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


@contextmanager
def session():
    """Transaction avec commit automatique et rollback en cas d'erreur."""
    conn = connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init():
    with session() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS repos (
            id INTEGER PRIMARY KEY, full_name TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
            owner TEXT NOT NULL, description TEXT, url TEXT NOT NULL, language TEXT,
            topics TEXT NOT NULL DEFAULT '[]', theme TEXT NOT NULL DEFAULT '📦 Divers',
            stars INTEGER NOT NULL DEFAULT 0, forks INTEGER NOT NULL DEFAULT 0,
            open_issues INTEGER NOT NULL DEFAULT 0, license TEXT, created_at TEXT,
            pushed_at TEXT, avatar TEXT, stars_prev INTEGER NOT NULL DEFAULT 0,
            stars_gain INTEGER NOT NULL DEFAULT 0, search_text TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_repos_theme ON repos(theme);
        CREATE INDEX IF NOT EXISTS idx_repos_stars ON repos(stars DESC);
        CREATE INDEX IF NOT EXISTS idx_repos_language ON repos(language);
        CREATE INDEX IF NOT EXISTS idx_repos_gain ON repos(stars_gain DESC);
        CREATE TABLE IF NOT EXISTS history (
            repo_id INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
            date TEXT NOT NULL, stars INTEGER NOT NULL, PRIMARY KEY(repo_id, date)
        );
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)


def set_meta(key, value, conn=None):
    """Crée ou remplace une métadonnée, en réutilisant une transaction si fournie."""
    sql = "INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value"
    if conn is not None:
        conn.execute(sql, (key, str(value)))
    else:
        with session() as own:
            own.execute(sql, (key, str(value)))


def get_meta(key, default=None, conn=None):
    """Lit une métadonnée avec valeur de repli facultative."""
    if conn is not None:
        row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default
    with connect() as own:
        row = own.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default
