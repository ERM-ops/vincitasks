# VinciTasks

![CI](https://github.com/ERM-ops/vincitasks/actions/workflows/ci.yml/badge.svg)

API de gestion de tâches utilisée comme fil rouge du module **CI/CD – M1** (Mastère DevOps, Sup de Vinci 2026-2027).

## Lancer en local

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest                           # tests
ruff check .                     # analyse de style
python wsgi.py                   # API sur http://localhost:8000
```

## Points d'entrée

| Méthode | Route | Rôle |
|---|---|---|
| GET | / | Interface web dans un navigateur ; nom, version et liste des routes (JSON) pour un client d'API |
| GET | /api | Nom, version et liste des routes (JSON) |
| GET | /health | État et version de l'application |
| GET | /tasks | Liste des tâches (filtre optionnel `?priorite=basse\|normale\|haute`) |
| POST | /tasks | Crée une tâche `{"title": "...", "priorite": "normale"}` (priorité optionnelle) |
| GET | /tasks/<id> | Détail d'une tâche |
| POST | /tasks/<id>/done | Marque une tâche comme terminée |
| GET | /tasks/search?q= | Recherche par titre |
| POST | /tasks/import | Import YAML d'une liste de titres |
