def test_infos_api(client):
    resp = client.get("/api")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["application"] == "VinciTasks"
    assert data["version"] == client.get("/health").get_json()["version"]
    assert "GET /health" in data["routes"]
    assert "GET /tasks" in data["routes"]


def test_racine_json_pour_un_client_api(client):
    for accept in (None, "*/*", "application/json"):
        headers = {"Accept": accept} if accept else {}
        resp = client.get("/", headers=headers)
        assert resp.status_code == 200
        assert resp.mimetype == "application/json"
        assert resp.get_json()["application"] == "VinciTasks"


def test_page_web_pour_un_navigateur(client):
    navigateur = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    resp = client.get("/", headers={"Accept": navigateur})
    assert resp.status_code == 200
    assert resp.mimetype == "text/html"
    assert resp.headers["Vary"] == "Accept"
    page = resp.get_data(as_text=True)
    assert "<title>VinciTasks</title>" in page
    assert client.get("/health").get_json()["version"] in page


def test_fichiers_de_la_page_web(client):
    for fichier in ("/static/app.js", "/static/style.css"):
        resp = client.get(fichier)
        assert resp.status_code == 200
        resp.close()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_create_and_list(client):
    resp = client.post("/tasks", json={"title": "Écrire le pipeline"})
    assert resp.status_code == 201
    assert resp.get_json()["done"] is False
    tasks = client.get("/tasks").get_json()
    assert [t["title"] for t in tasks] == ["Écrire le pipeline"]


def test_title_required(client):
    resp = client.post("/tasks", json={"title": "  "})
    assert resp.status_code == 400


def test_complete_task(client):
    task_id = client.post("/tasks", json={"title": "Relire la PR"}).get_json()["id"]
    resp = client.post(f"/tasks/{task_id}/done")
    assert resp.status_code == 200
    assert resp.get_json()["done"] is True


def test_unknown_task(client):
    assert client.get("/tasks/999").status_code == 404


def test_search(client):
    client.post("/tasks", json={"title": "Configurer la CI"})
    client.post("/tasks", json={"title": "Déployer en recette"})
    titles = [t["title"] for t in client.get("/tasks/search?q=CI").get_json()]
    assert titles == ["Configurer la CI"]


def test_priorite_par_defaut(client):
    resp = client.post("/tasks", json={"title": "Sans priorité"})
    assert resp.status_code == 201
    assert resp.get_json()["priorite"] == "normale"


def test_priorite_haute_acceptee(client):
    resp = client.post("/tasks", json={"title": "Urgent", "priorite": "haute"})
    assert resp.status_code == 201
    assert resp.get_json()["priorite"] == "haute"


def test_priorite_invalide_refusee(client):
    for valeur in ("urgente", ["haute"], {"niveau": "haute"}):
        resp = client.post("/tasks", json={"title": "Invalide", "priorite": valeur})
        assert resp.status_code == 400
    assert client.get("/tasks").get_json() == []


def test_filtre_par_priorite(client):
    client.post("/tasks", json={"title": "Corriger la prod", "priorite": "haute"})
    client.post("/tasks", json={"title": "Ranger le wiki", "priorite": "basse"})
    client.post("/tasks", json={"title": "Relire la PR"})
    titres = [t["title"] for t in client.get("/tasks?priorite=haute").get_json()]
    assert titres == ["Corriger la prod"]


def test_sans_filtre_toutes_les_taches(client):
    client.post("/tasks", json={"title": "Corriger la prod", "priorite": "haute"})
    client.post("/tasks", json={"title": "Ranger le wiki", "priorite": "basse"})
    assert len(client.get("/tasks").get_json()) == 2


def test_filtre_priorite_invalide_refuse(client):
    resp = client.get("/tasks?priorite=urgente")
    assert resp.status_code == 400
