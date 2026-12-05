"""API JSON Flask : filtres, exploration et données agrégées StarVault."""
import json
import random
import re
import sqlite3
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from app.db import connect, init, get_meta

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
app = Flask(__name__, static_folder=str(WEB_DIR), static_url_path="")

@app.get("/")
def index():
    return send_from_directory(str(WEB_DIR), "index.html")
SORTS = {
    "stars": "stars DESC, full_name COLLATE NOCASE",
    "gain": "stars_gain DESC, stars DESC",
    "recent": "created_at DESC, stars DESC",
    "active": "pushed_at DESC, stars DESC",
    "name": "full_name COLLATE NOCASE ASC",
}


def row_to_dict(row):
    item = dict(row)
    try:
        item["topics"] = json.loads(item.get("topics") or "[]")
    except (TypeError, json.JSONDecodeError):
        item["topics"] = []
    return item


@app.errorhandler(Exception)
def handle_error(error):
    app.logger.exception("Erreur API")
    return jsonify(error="Erreur interne"), 500


@app.get("/health")
@app.get("/api/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="ok")
    except sqlite3.Error:
        return jsonify(status="error"), 503


@app.get("/meta")
@app.get("/api/meta")
def metadata():
    init()
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM repos").fetchone()[0]
        themes = [dict(r) for r in conn.execute("SELECT theme, COUNT(*) AS count FROM repos GROUP BY theme ORDER BY count DESC, theme")]
        languages = [r[0] for r in conn.execute("SELECT DISTINCT language FROM repos WHERE language IS NOT NULL AND language!='' ORDER BY language")]
        return jsonify(total=total, themes=themes, languages=languages,
                       last_update=get_meta("last_update", None, conn),
                       min_stars=int(get_meta("min_stars", "20000", conn)))


@app.get("/repos")
@app.get("/api/repos")
def repos():
    init()
    clauses, params = [], []
    theme, lang, query = request.args.get("theme"), request.args.get("lang"), request.args.get("q", "")
    if theme:
        clauses.append("theme=?"); params.append(theme)
    if lang:
        clauses.append("language=?"); params.append(lang)
    if query:
        for term in query.split()[:8]:
            escaped = term.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            clauses.append("search_text LIKE ? ESCAPE '!' "); params.append(f"%{escaped.lower()}%")
    ids = request.args.get("ids")
    if ids is not None:
        valid = []
        for raw in ids.split(",")[:200]:
            if raw.isdigit(): valid.append(int(raw))
        if not valid:
            return jsonify(total=0, items=[])
        clauses.append("id IN (" + ",".join("?" for _ in valid) + ")"); params.extend(valid)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    sort = SORTS.get(request.args.get("sort", "stars"), SORTS["stars"])
    try:
        limit = min(200, max(1, int(request.args.get("limit", "36"))))
        offset = max(0, int(request.args.get("offset", "0")))
    except ValueError:
        return jsonify(error="limit et offset doivent être des entiers"), 400
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM repos" + where, params).fetchone()[0]
        rows = conn.execute("SELECT * FROM repos" + where + " ORDER BY " + sort + " LIMIT ? OFFSET ?", params + [limit, offset]).fetchall()
    return jsonify(total=total, items=[row_to_dict(r) for r in rows])


@app.get("/shooting-stars")
@app.get("/api/shooting-stars")
def shooting_stars():
    init()
    with connect() as conn:
        rows = conn.execute("SELECT * FROM repos WHERE stars_gain>0 ORDER BY stars_gain DESC, stars DESC LIMIT 10").fetchall()
    return jsonify(items=[row_to_dict(r) for r in rows])


@app.get("/sky")
@app.get("/api/sky")
def sky():
    init()
    with connect() as conn:
        rows = conn.execute("SELECT id,full_name,stars FROM repos ORDER BY stars DESC LIMIT 250").fetchall()
    return jsonify(items=[dict(r) for r in rows])


@app.get("/random")
@app.get("/api/random")
def random_repo():
    init()
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM repos").fetchone()[0]
        if not total:
            return jsonify(error="Aucun dépôt indexé"), 404
        row = conn.execute("SELECT * FROM repos LIMIT 1 OFFSET ?", (random.randrange(total),)).fetchone()
    return jsonify(row_to_dict(row))


@app.get("/repos/<int:repo_id>/history")
@app.get("/api/repos/<int:repo_id>/history")
def history(repo_id):
    init()
    with connect() as conn:
        rows = conn.execute("SELECT date,stars FROM history WHERE repo_id=? ORDER BY date", (repo_id,)).fetchall()
    return jsonify(items=[dict(r) for r in rows])
