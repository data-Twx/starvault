"""Synchronise les dépôts les plus étoilés depuis l'API GitHub Search."""
from contextlib import contextmanager
import json
import logging
import os
import re
import time
import unicodedata
from datetime import datetime, timezone
import requests
from app.db import connect, init, set_meta, DATA_DIR
from app.themes import classify

API = "https://api.github.com/search/repositories"
MIN_STARS = int(os.environ.get("MIN_STARS", "20000"))
TOKEN = os.environ.get("GITHUB_TOKEN", "")
LOG = logging.getLogger("starvault.updater")


def normalize(value):
    """Retire les accents et met en minuscules pour rendre la recherche robuste."""
    return "".join(c for c in unicodedata.normalize("NFKD", value or "") if not unicodedata.combining(c)).lower()


def get_page(session, query, page):
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    for attempt in range(5):
        try:
            response = session.get(API, params={"q": query, "sort": "stars", "order": "desc", "per_page": 100, "page": page}, headers=headers, timeout=30)
            if response.status_code in (403, 429):
                reset = response.headers.get("X-RateLimit-Reset")
                delay = max(5, min(900, int(reset) - int(time.time()))) if reset and reset.isdigit() else min(60, 15 * (attempt + 1))
                LOG.warning("Quota GitHub atteint ; pause de %ss", delay); time.sleep(delay); continue
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            if attempt == 4: raise
            delay = 2 ** attempt
            LOG.warning("Erreur réseau (%s), nouvel essai dans %ss", exc, delay); time.sleep(delay)
    return {"items": [], "total_count": 0}


def search_all():
    """Récupère chaque tranche d'au plus 1000 résultats sans doublons."""
    repos, seen = [], set()
    pending = [(MIN_STARS, 2_000_000)]
    with requests.Session() as session:
        while pending:
            low, high = pending.pop()
            query = f"stars:{low}..{high}"
            first = get_page(session, query, 1)
            count = int(first.get("total_count", 0))
            if count > 1000 and low < high:
                mid = (low + high) // 2
                # Traiter les demi-intervalles séparément, sans perdre les plus étoilés.
                pending.append((low, mid))
                pending.append((mid + 1, high))
                continue
            pages = min(10, (count + 99) // 100)
            for page in range(1, pages + 1):
                payload = first if page == 1 else get_page(session, query, page)
                for item in payload.get("items", []):
                    if item["id"] not in seen:
                        seen.add(item["id"])
                        repos.append(item)
                if page < pages:
                    time.sleep(2)
    return repos


def store(items):
    today = datetime.now(timezone.utc).date().isoformat()
    ids = []
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        for repo in items:
            rid = int(repo["id"]); ids.append(rid)
            old = conn.execute("SELECT stars FROM repos WHERE id=?", (rid,)).fetchone()
            previous = int(old["stars"]) if old else int(repo.get("stargazers_count", 0))
            stars = int(repo.get("stargazers_count", 0))
            topics = repo.get("topics") or []
            theme = classify({"name": repo.get("name"), "description": repo.get("description"), "topics": topics})
            license_info = repo.get("license") or {}
            search_text = normalize(" ".join([repo.get("full_name", ""), repo.get("description") or "", " ".join(topics), repo.get("language") or "", theme]))
            conn.execute("""INSERT INTO repos(id,full_name,name,owner,description,url,language,topics,theme,stars,forks,open_issues,license,created_at,pushed_at,avatar,stars_prev,stars_gain,search_text,updated_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
            full_name=excluded.full_name,name=excluded.name,owner=excluded.owner,description=excluded.description,url=excluded.url,language=excluded.language,topics=excluded.topics,theme=excluded.theme,stars=excluded.stars,forks=excluded.forks,open_issues=excluded.open_issues,license=excluded.license,created_at=excluded.created_at,pushed_at=excluded.pushed_at,avatar=excluded.avatar,stars_prev=excluded.stars_prev,stars_gain=excluded.stars_gain,search_text=excluded.search_text,updated_at=excluded.updated_at""",
            (rid, repo.get("full_name", ""), repo.get("name", ""), (repo.get("owner") or {}).get("login", ""), repo.get("description"), repo.get("html_url", ""), repo.get("language"), json.dumps(topics, ensure_ascii=False), theme, stars, int(repo.get("forks_count", 0)), int(repo.get("open_issues_count", 0)), license_info.get("spdx_id"), repo.get("created_at"), repo.get("pushed_at"), (repo.get("owner") or {}).get("avatar_url"), previous, max(0, stars - previous), search_text, datetime.now(timezone.utc).isoformat()))
            conn.execute("INSERT OR REPLACE INTO history(repo_id,date,stars) VALUES(?,?,?)", (rid, today, stars))
        if ids:
            placeholders = ",".join("?" for _ in ids)
            conn.execute(f"DELETE FROM repos WHERE id NOT IN ({placeholders})", ids)
        else:
            conn.execute("DELETE FROM repos")
        set_meta("last_update", datetime.now(timezone.utc).isoformat(), conn)
        set_meta("min_stars", MIN_STARS, conn)
        conn.commit()


@contextmanager
def update_lock():
    """Verrou inter-processus portable, sans dépendance à cron ou Linux."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    lock_path = DATA_DIR / "update.lock"
    with open(lock_path, "a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                if lock.read(1) == b"":
                    lock.seek(0); lock.write(b"0"); lock.flush()
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                try:
                    yield
                finally:
                    lock.seek(0); msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                try: yield
                finally: fcntl.flock(lock, fcntl.LOCK_UN)
        except (BlockingIOError, OSError) as exc:
            if isinstance(exc, BlockingIOError) or getattr(exc, "errno", None) in (11, 13, 36):
                raise RuntimeError("Une synchronisation est déjà en cours") from exc
            raise


def main():
    init()
    try:
        with update_lock():
            LOG.info("Collecte des dépôts à au moins %s étoiles", MIN_STARS)
            items = search_all()
            store(items)
            LOG.info("Synchronisation terminée : %s dépôts", len(items))
    except RuntimeError as exc:
        LOG.info("%s", exc)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    main()
