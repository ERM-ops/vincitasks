import yaml
from flask import Blueprint, current_app, jsonify, make_response, render_template, request

from app.db import get_db

bp = Blueprint("api", __name__)

PRIORITES = ("basse", "normale", "haute")


def _to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "done": bool(row["done"]),
        "priorite": row["priority"],
    }


ROUTES = (
    "GET /",
    "GET /api",
    "GET /health",
    "GET /tasks",
    "POST /tasks",
    "GET /tasks/<id>",
    "POST /tasks/<id>/done",
    "GET /tasks/search?q=",
    "POST /tasks/import",
)


def _infos_api():
    return jsonify(
        application="VinciTasks",
        version=current_app.config["APP_VERSION"],
        routes=list(ROUTES),
    )


@bp.get("/")
def index():
    """Page web pour un navigateur, données JSON pour un client d'API."""
    choix = request.accept_mimetypes.best_match(
        ["application/json", "text/html"], default="application/json"
    )
    if choix == "text/html":
        page = render_template("index.html", version=current_app.config["APP_VERSION"])
        resp = make_response(page)
    else:
        resp = _infos_api()
    resp.headers["Vary"] = "Accept"
    return resp


@bp.get("/api")
def api_index():
    return _infos_api()


@bp.get("/health")
def health():
    return jsonify(status="ok", version=current_app.config["APP_VERSION"])


@bp.get("/tasks")
def list_tasks():
    priorite = request.args.get("priorite")
    db = get_db()
    if priorite is None:
        rows = db.execute("SELECT * FROM tasks ORDER BY id").fetchall()
    else:
        if priorite not in PRIORITES:
            valeurs = ", ".join(PRIORITES)
            return jsonify(error=f"Priorité invalide, valeurs autorisées : {valeurs}"), 400
        rows = db.execute(
            "SELECT * FROM tasks WHERE priority = ? ORDER BY id", (priorite,)
        ).fetchall()
    return jsonify([_to_dict(r) for r in rows])


@bp.post("/tasks")
def create_task():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return jsonify(error="Le champ 'title' est obligatoire"), 400
    priorite = data.get("priorite", "normale")
    if priorite not in PRIORITES:
        valeurs = ", ".join(PRIORITES)
        return jsonify(error=f"Priorité invalide, valeurs autorisées : {valeurs}"), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO tasks (title, priority) VALUES (?, ?)", (title, priorite)
    )
    db.commit()
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(_to_dict(row)), 201


@bp.get("/tasks/<int:task_id>")
def get_task(task_id):
    row = get_db().execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        return jsonify(error="Tâche introuvable"), 404
    return jsonify(_to_dict(row))


@bp.post("/tasks/<int:task_id>/done")
def complete_task(task_id):
    db = get_db()
    cur = db.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Tâche introuvable"), 404
    return get_task(task_id)


@bp.get("/tasks/search")
def search_tasks():
    q = request.args.get("q", "")
    # Requête paramétrée : la saisie est transmise comme une valeur, jamais comme du SQL
    rows = get_db().execute(
        "SELECT * FROM tasks WHERE title LIKE ? ORDER BY id", (f"%{q}%",)
    ).fetchall()
    return jsonify([_to_dict(r) for r in rows])


@bp.post("/tasks/import")
def import_tasks():
    """Importe une liste de tâches au format YAML."""
    try:
        # safe_load ne crée que des types simples : un document YAML ne peut pas créer d'objet
        data = yaml.safe_load(request.get_data(as_text=True))
    except yaml.YAMLError:
        return jsonify(error="Document YAML invalide ou non autorisé"), 400
    if data is None:
        data = []
    if not isinstance(data, list):
        return jsonify(error="Le document doit être une liste de tâches"), 400
    db = get_db()
    for item in data:
        db.execute("INSERT INTO tasks (title) VALUES (?)", (str(item),))
    db.commit()
    return jsonify(imported=len(data)), 201
