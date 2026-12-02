"""Tests de non-régression des failles détectées au TP 3B.

Chaque test rejoue une attaque : il échoue sur le code d'origine
et passe une fois la faille corrigée.
"""
import runpy
from pathlib import Path

from flask import Flask

RACINE = Path(__file__).resolve().parent.parent


def test_recherche_injection_sql_ne_renvoie_rien(client):
    """B608 / tainted-sql-string : la saisie ne doit jamais être interprétée comme du SQL."""
    client.post("/tasks", json={"title": "Tâche confidentielle"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_avec_apostrophe(client):
    """Une apostrophe dans la recherche reste un caractère, pas une fin de chaîne SQL."""
    client.post("/tasks", json={"title": "Préparer l'audit"})
    resp = client.get("/tasks/search", query_string={"q": "l'audit"})
    assert resp.status_code == 200
    assert [t["title"] for t in resp.get_json()] == ["Préparer l'audit"]


def test_import_yaml_refuse_les_objets_python(client):
    """B506 / avoid-pyyaml-load : un document YAML ne doit pas pouvoir exécuter de commande."""
    charge = '!!python/object/apply:os.system ["echo test-securite-vincitasks"]'
    resp = client.post("/tasks/import", data=charge, content_type="application/x-yaml")
    assert resp.status_code == 400
    assert client.get("/tasks").get_json() == []


def test_import_yaml_liste_de_taches(client):
    """Le correctif garde l'usage normal : une liste YAML de titres crée les tâches."""
    resp = client.post(
        "/tasks/import", data="- Écrire les tests\n- Corriger la faille\n",
        content_type="application/x-yaml",
    )
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2
    assert [t["title"] for t in client.get("/tasks").get_json()] == [
        "Écrire les tests", "Corriger la faille",
    ]


def test_serveur_de_developpement_sans_debug_ni_ecoute_globale(monkeypatch, tmp_path):
    """B104 / avoid_app_run_with_bad_host : ni débogueur, ni écoute sur toutes les interfaces."""
    appel = {}

    def faux_run(self, host=None, port=None, debug=None, **options):
        appel.update(host=host, debug=debug)

    # On intercepte le lancement du serveur au lieu de le démarrer
    monkeypatch.setattr(Flask, "run", faux_run)
    monkeypatch.setattr("app.config.Config.DATABASE", str(tmp_path / "dev.db"))
    runpy.run_path(str(RACINE / "wsgi.py"), run_name="__main__")

    assert appel, "wsgi.py doit lancer le serveur de développement"
    assert appel["debug"] is not True
    assert appel["host"] in (None, "127.0.0.1", "localhost")
