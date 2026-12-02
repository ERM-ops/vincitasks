from app import create_app

app = create_app()

if __name__ == "__main__":
    # Serveur de développement, pour un lancement local uniquement.
    # En conteneur, l'application est servie par gunicorn (voir le Dockerfile).
    # Écoute locale seulement, sans le débogueur interactif, qui permet d'exécuter du code.
    app.run(host="127.0.0.1", port=8000, debug=False)
