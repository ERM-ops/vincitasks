# Etape 1 (build) : installation des dependances dans /install
FROM python:3.12-slim AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Etape 2 (image finale) : Python, les dependances deja installees et le code, rien d'autre
FROM python:3.12-slim

# Correctifs de securite Debian publies apres la construction de l'image de base
# (exemple : CVE-2026-124851 sur libzstd1, corrigee par DSA-6657-1). Regles R3 et R5.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

ENV VINCITASKS_DB=/tmp/vincitasks.db \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser

COPY --from=build /install /usr/local

WORKDIR /app
COPY app/ ./app/
COPY wsgi.py .

# La version change a chaque build : on la declare le plus tard possible
# pour ne pas invalider le cache des couches precedentes.
ARG APP_VERSION=0.0.0-dev
ENV APP_VERSION=${APP_VERSION}

USER 10001

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).status == 200 else 1)"]

CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]