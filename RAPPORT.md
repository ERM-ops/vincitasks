# Rapport de TP – CI/CD M1

| Élément | Valeur |
|---|---|
| Étudiant | Elyes ROUILLE |
| Module | CI/CD – M1, Mastère DevOps, Sup de Vinci 2026-2027 |
| Dépôt | https://github.com/ERM-ops/vincitasks |
| Application | VinciTasks, API Flask de gestion de tâches |
| Modalité | Travail individuel |

## Synthèse

Au départ, le code de VinciTasks était poussé directement sur `main`, sans revue ni test automatique. Au terme des deux premiers jours, toute modification passe par une Pull Request validée par une CI obligatoire. Chaque fusion produit une image Docker versionnée, déployée automatiquement en recette, puis en production après approbation. Une procédure de retour arrière a été éprouvée : la version précédente a été restaurée en 59 secondes.

```mermaid
flowchart LR
    PR["Pull Request vers main"] --> LINT["CI : Lint (ruff)"]
    LINT --> T311["Tests Python 3.11"]
    LINT --> T312["Tests Python 3.12"]
    T311 --> MERGE["Fusion dans main<br/>(checks obligatoires verts)"]
    T312 --> MERGE
    MERGE --> IMG["CD : image Docker<br/>publiée sur GHCR"]
    TAG["Tag vX.Y.Z"] --> IMG
    IMG --> REC["Recette<br/>déploiement par digest<br/>+ test de fumée"]
    REC --> APPRO{"Approbation"}
    APPRO --> PROD["Production<br/>déploiement par digest<br/>+ test de fumée"]
    PROD -->|tags de version uniquement| REL["Release GitHub"]
    RB["Rollback manuel<br/>(version X.Y.Z)"] --> APPRO
```

### Rendus

| Tag | Date | Contenu |
|---|---|---|
| `rendu-jour1` | 30/11, 16h33 | État de `main` au moment du rendu du jour 1. Le rapport des TP 1B et 1C était alors dans la PR #10, ouverte mais pas encore fusionnée. |
| `rendu-jour1-complet` | 01/12 | Jour 1 complet, avec les étapes 12 et 13 du TP 1C. |
| `rendu-jour2` | 01/12 | Jour 2 complet : conteneurisation, déploiement continu, release et retour arrière. |

## Jour 1 – Contrôle des changements et premier pipeline

### Correspondance avec la grille d'évaluation

| Critère | Points | Où le trouver |
|---|---|---|
| Branche `main` protégée : PR obligatoire, push forcé et suppression interdits, pas de contournement | 4 | TP 1A – Règles de protection |
| Preuve du refus de push direct | 2 | TP 1A – Preuve du refus de push direct |
| CODEOWNERS et modèle de PR présents et utilisés | 2 | TP 1A – Contributions (PR #1) ; modèle rempli sur toutes les PR |
| PR « priorite » : commits conventionnels, 2 tests, revue avec commentaire | 3 | TP 1A – Contributions (PR #2) |
| Workflow : 2 jobs, `needs`, matrice, permissions minimales, artefact JUnit | 4 | TP 1C – Deux jobs, matrice et artefact JUnit |
| Cache pip et mesures de durée argumentées | 2 | TP 1C – Durée du pipeline avant / après cache |
| Checks obligatoires et preuve du blocage d'une PR en échec | 2 | TP 1C – Checks obligatoires et preuve du blocage |

### TP 1A – Règles de protection choisies et justification

Ruleset `protection-main`, statut Active, appliqué à la branche par défaut (`main`), liste de contournement vide.

| Règle | Risque couvert |
|---|---|
| Require a pull request before merging | Aucun code n'arrive sur main sans PR visible et relue, ce qui évite le scénario des deux incidents : du code poussé directement, jamais testé. |
| Restrict deletions | Empêche de supprimer main, par erreur ou par malveillance. |
| Block force pushes | Empêche de réécrire l'historique de main et donc d'effacer des commits déjà intégrés. |
| Dismiss stale pull request approvals | Une approbation ne vaut que pour le code relu : un nouveau commit l'annule. |
| Require conversation resolution before merging | Impossible de fusionner en laissant une remarque de relecture sans réponse. |
| Liste de contournement vide | Les règles s'appliquent aussi à l'administrateur, dont le compte est le plus dangereux s'il est compromis. |
| Require status checks to pass (ajouté au TP 1C) | Une PR dont le lint ou les tests échouent ne peut pas être fusionnée. |
| Require branches to be up to date (ajouté au TP 1C) | Une PR doit intégrer la dernière version de main et être retestée avant la fusion. Deux PR vertes séparément ne peuvent donc pas casser main une fois réunies. |

Choix liés au travail en solo :
- 0 approbation obligatoire : GitHub n'autorise pas l'auteur d'une PR à l'approuver. Avec 1 approbation obligatoire, aucune PR ne pourrait être fusionnée.
- « Require review from Code Owners » non activé, pour la même raison : je suis le seul code owner déclaré dans `.github/CODEOWNERS`.
- Limite assumée : sans second relecteur, l'outil ne garantit pas le principe des « quatre yeux ». En équipe, je passerais à 1 approbation obligatoire et j'activerais la revue par les code owners.

![Ruleset protection-main : actif, liste de contournement vide, cible main](docs/captures/j1-rules.png)

### TP 1A – Preuve du refus de push direct

Un commit poussé directement sur `main` est refusé par GitHub (`GH013: Repository rule violations`, « Changes must be made through a pull request »). Le commit local a ensuite été annulé avec `git reset --hard origin/main`.

![Refus du push direct sur main](docs/captures/j1-refus-push-direct.png)

### TP 1A – Contributions par Pull Request

- PR #1 (`chore/regles-contribution`) : ajout de `.github/CODEOWNERS` et du modèle de PR `.github/pull_request_template.md`.
- PR #2 (`feat/priorite-taches`) : ajout du champ `priorite` (basse, normale, haute ; normale par défaut ; réponse 400 si la valeur est invalide). Deux commits au format Conventional Commits, `feat:` puis `test:`. Trois tests ajoutés, soit 9 tests au total. Modèle de PR rempli. Fusion en merge commit pour garder les deux commits visibles dans l'historique.

![Tests, commits et push de la branche feat/priorite-taches](docs/captures/j1-pr-priorite-2.png)

![PR #2 : modèle rempli, commits, commentaire et fusion](docs/captures/j1-pr-priorite.png)

Relecture : sans binôme, j'ai laissé un commentaire de validation sur la PR #2 depuis mon propre compte. Ce n'est pas une relecture indépendante : c'est la limite du travail en solo décrite plus haut.

### TP 1B – Premier pipeline d'intégration continue

Workflow `.github/workflows/ci.yml`, ajouté par la PR #6 :
- déclenché sur chaque Pull Request vers `main` et sur chaque push sur `main` ;
- permissions réduites à `contents: read` : le pipeline peut lire le dépôt mais rien y écrire ;
- un job `test` sur `ubuntu-latest` : récupération du code, Python 3.12, `pip install -r requirements-dev.txt`, `ruff check .`, puis `pytest --junitxml=rapport-tests.xml`.

Mesures (exécution #2, sur `main` après la fusion de la PR #6) : durée totale 13 s, dont 9 s pour le job `test`. L'étape `pip install` prend 3 s (relevée sur l'exécution #3, même workflow, sans cache). Une exécution ultérieure identique (#5) a pris 11 s au total et 7 s pour le job : les durées varient de quelques secondes d'une exécution à l'autre.

![Exécution sur main après la PR #6](docs/captures/j1b-run-main-resume.png)

![Détail des étapes du job test et de leurs durées](docs/captures/j1b-pipeline-vert.png)

Avertissement observé : « Node.js 20 is deprecated ». Les versions d'actions imposées par le sujet (`checkout@v4`, `setup-python@v5`, puis `upload-artifact@v4`) ciblent Node.js 20, que les runners GitHub ne fournissent plus : elles sont forcées à tourner sur Node.js 24. Elles fonctionnent, mais une mise à jour vers leurs versions majeures récentes est à prévoir.

### TP 1B – Analyse d'un échec volontaire

PR #7 : le commit `test: casse volontaire de test_health` fait attendre `"ko"` au lieu de `"ok"` à `test_health`.
- Le pipeline passe au rouge sur la PR. La cause apparaît dans les logs de l'étape pytest : `FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'` (1 test en échec, 8 réussis).
- La modification est annulée avec `git revert HEAD`. Cette commande crée un nouveau commit qui défait le précédent, sans réécrire l'historique. Le pipeline repasse au vert.
- La PR a été fusionnée après le revert : le code de `main` est inchangé, et la casse puis son annulation restent visibles dans l'historique.

![Commit qui casse test_health et push de la branche](docs/captures/j1b-casser_pipeline.png)

![PR #7 en échec : CI / test (pull_request) Failing](docs/captures/j1b-casser_pipeline-2.png)

![Ligne de cause dans les logs](docs/captures/j1b-log-echec.png)

![git revert et push de l'annulation](docs/captures/j1b-casser_pipeline-correction.png)

![Retour au vert après git revert](docs/captures/j1b-pr-vert-apres-revert.png)

**Combien de temps entre le push et la détection de l'échec ?** Environ 13 à 15 secondes : l'exécution en échec (#3) a duré 13 s, auxquelles s'ajoutent quelques secondes d'attente avant le démarrage.

**Pourquoi cette durée est-elle importante ?** Plus le retour est rapide, plus la correction est simple. Le développeur a encore son code en tête et n'a pas commencé autre chose. Un retour lent pousse au contraire à enchaîner sur une autre tâche, à empiler les modifications ou à fusionner sans attendre le résultat. Une erreur détectée tard coûte plus cher, car il faut retrouver le contexte et parfois défaire le travail des autres. Enfin, si le pipeline devient trop lent, l'équipe finit par le contourner : il perd alors son rôle de garde-fou.

### TP 1C – Deux jobs, matrice et artefact JUnit

PR #8 :
- Job `Lint (ruff)` sur Python 3.12.
- Job `Tests (Python 3.11 / 3.12)` : il ne démarre que si le lint réussit (`needs: lint`) et tourne sur deux versions de Python (matrice). `fail-fast: false` laisse les deux versions aller jusqu'au bout même si l'une échoue, ce qui permet de savoir si un problème est propre à une version.
- Archivage du rapport JUnit de chaque version avec `actions/upload-artifact@v4`, même en cas d'échec (`if: always()`). Chaque artefact porte la version de Python dans son nom (`rapport-tests-python-3.11`, `rapport-tests-python-3.12`) : en v4, deux artefacts d'une même exécution ne peuvent pas avoir le même nom.

Exécution #7, sur `main` après la fusion : durée totale 25 s, dont 8 s pour le lint, et 2 artefacts produits.

![Graphe lint puis tests en matrice](docs/captures/j1c-graphe-artefacts.png)

![Artefacts JUnit, un par version de Python](docs/captures/j1c-artefacts-junit.png)

### TP 1C – Durée du pipeline avant / après cache

PR #9 : cache pip de `actions/setup-python` (`cache: pip`), avec une clé calculée sur `requirements-dev.txt`. Les mesures portent sur le job `Lint (ruff)` : il installe les mêmes dépendances, avec la même version de Python, que le job du TP 1B.

| Étape | Sans cache (TP 1B) | Passage 1 : cache vide | Passage 2 : cache restauré |
|---|---|---|---|
| `setup-python` | non relevé | 2 s | 4 s |
| `pip install` | 3 s | 4 s | 4 s |
| Fin de job (`Post setup-python`) | – | 1 s (enregistrement du cache) | 1 s |
| Job `Lint (ruff)` complet | – | 12 s | 13 s |

Preuves dans les logs :
- passage 1 : « pip cache is not found », puis « Cache saved with the key: setup-python-Linux-x64-…-python-3.12.16-pip-… » ;
- passage 2 : « Cache restored from key » avec la même clé, pour un cache d'environ 15 Mo.

![Passage 1 : durées et enregistrement du cache](docs/captures/j1c-cache-passage1.png)

![Passage 2 : cache restauré](docs/captures/j1c-cache-passage2.png)

**Analyse.** Le cache n'apporte aucun gain sur ce projet ; il fait même perdre environ 2 secondes au second passage. Trois raisons :
1. Le cache pip ne garde que les paquets téléchargés. `pip install` doit toujours vérifier les versions et installer chaque paquet, d'où une durée inchangée (4 s).
2. Les dépendances sont peu nombreuses et légères. Les télécharger depuis PyPI, sur le réseau des serveurs GitHub, est presque aussi rapide que restaurer et décompresser une archive de 15 Mo, d'où `setup-python` qui passe de 2 à 4 s.
3. Les durées sont affichées à la seconde et varient d'une exécution à l'autre : le même job a pris 7 s ou 9 s selon l'exécution au TP 1B. Un écart de 1 à 2 secondes reste dans la marge de variation. Pour conclure solidement, il faudrait comparer la moyenne de plusieurs exécutions.

Le cache devient utile avec des dépendances lourdes (plusieurs centaines de Mo), des paquets compilés à l'installation, ou un grand nombre d'exécutions par jour. Il rend aussi le pipeline moins dépendant d'une lenteur ou d'une panne de PyPI.

Limite relevée : la clé du cache ne dépend que de `requirements-dev.txt`, qui inclut `requirements.txt` via `-r`. Modifier uniquement `requirements.txt` ne renouvellerait donc pas la clé. `cache-dependency-path: requirements*.txt` serait plus juste.

### TP 1C – Annulation des exécutions obsolètes et badge

Ajoutés dans la PR #9 :
- Bloc `concurrency` (`group: ci-${{ github.ref }}`, `cancel-in-progress: true`). Les exécutions d'une même branche forment un groupe : quand un nouveau commit arrive, l'exécution en cours est annulée, car elle teste du code déjà dépassé. On économise ainsi des minutes de runner et on obtient plus vite le résultat qui compte.
- Vérification : deux commits vides poussés à quelques secondes d'intervalle sur la branche de la PR #9 (« ci: verification de l'annulation (1/2) » puis « (2/2) »). L'exécution du premier a été annulée, comme le montre l'onglet Actions du dépôt.
- Badge de statut en haut du README. Il affiche le résultat de la dernière exécution du workflow sur la branche par défaut.

Limite : avec ce groupe, l'annulation s'applique aussi à `main`. Si deux fusions se suivent de près, l'exécution de la première est annulée, et un commit de `main` peut ne jamais être entièrement validé. Amélioration possible : n'annuler que sur les PR, avec `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`.

### TP 1C – Checks obligatoires et preuve du blocage

Dans le ruleset `protection-main` :
- **Require status checks to pass**, avec les checks `Lint (ruff)`, `Tests (Python 3.11)` et `Tests (Python 3.12)` ;
- **Require branches to be up to date before merging**.

Le lint est rendu obligatoire au même titre que les tests. Si le lint échoue, les jobs de tests sont « sautés », et GitHub compte un job sauté comme réussi pour un check obligatoire : sans le lint dans la liste, une PR qui casse le style ne serait pas bloquée.

Preuve, PR #11 : un commit casse volontairement `test_health`. `Lint (ruff)` passe, `Tests (Python 3.11)` et `Tests (Python 3.12)` échouent, et la fusion est bloquée. La PR a ensuite été fermée sans fusion.

![Checks obligatoires dans le ruleset](docs/captures/j1c-ruleset-checks.png)

![Fusion bloquée sur une PR en échec](docs/captures/j1c-merge-bloque.png)

### Difficultés rencontrées (jour 1)

- Le premier commit a été poussé sans le préfixe `chore:`. Il n'est plus corrigeable, puisque le ruleset interdit de réécrire l'historique de `main`. Cela montre l'intérêt de vérifier un commit avant de le pousser.
- Après le refus du push direct, le commit de test restait en local : ma branche avait un commit d'avance sur `origin/main`. Il a fallu l'annuler avec `git reset --hard origin/main`.
- La première version de ce rapport contenait un en-tête dupliqué. Je l'ai corrigée par de nouvelles PR : `main` étant protégée, même une correction de documentation passe par une PR.
- La PR #7, prévue pour être fermée sans fusion, a été fusionnée. Ce n'est pas bloquant, car le revert annule la casse, mais l'historique de `main` contient ces deux commits.
- La PR #8 a été fusionnée avant l'ajout du cache. Son titre et sa description ont été corrigés ensuite, mais le message du commit de fusion garde le titre initial, qui mentionnait le cache et la concurrence.
- Le cache n'a pas réduit la durée du pipeline. Il a fallu comprendre ce qu'il contient réellement pour interpréter les mesures.

### Ce que je retiens du jour 1

- Le contrôle des changements repose sur des règles appliquées par l'outil, pas sur la bonne volonté de chacun : même l'administrateur du dépôt passe par une PR.
- Un pipeline n'a de valeur que s'il est obligatoire. Tant que les checks ne sont pas requis, une PR en échec reste fusionnable.
- Le premier maillon d'une chaîne de jobs doit lui aussi être obligatoire, car un job sauté compte comme réussi.
- Un pipeline rapide est un pipeline utilisé : la détection d'un test cassé en 13 s permet de corriger avant de passer à autre chose. Une optimisation comme le cache doit être mesurée, pas supposée.

## Jour 2 – Build, versionnement et déploiement continu

### Correspondance avec la grille d'évaluation

| Critère | Points | Où le trouver |
|---|---|---|
| Dockerfile : multi-stage, slim, non root, gunicorn, `APP_VERSION`, healthcheck | 4 | TP 2A – Dockerfile |
| Image publiée sur GHCR avec tags sha et semver, cache de build | 3 | TP 2A – Publication de l'image ; Version 1.0.0 |
| Permissions minimales par job, aucun secret en clair | 2 | TP 2B – Déploiement par digest (tableau des permissions) |
| Environnements recette et production, approbation obligatoire en production | 3 | TP 2B – Environnements |
| Déploiement par digest et test de fumée vérifiant la version | 3 | TP 2B – Déploiement par digest et test de fumée |
| Release v1.1.0 publiée et justification semver | 2 | TP 2C – Release v1.1.0 |
| Retour arrière fonctionnel, temps de restauration mesuré et analysé | 2 | TP 2C – Workflow de retour arrière ; Exercice d'incident |
| Qualité du rapport : tailles d'images, tag ou digest, captures | 1 | TP 2A – Dockerfile ; Version 1.0.0 |

### TP 2A – Dockerfile

Le `Dockerfile` respecte les exigences du sujet :

| Exigence | Mise en œuvre |
|---|---|
| Multi-stage | Une étape `build` installe les dépendances dans `/install` ; l'image finale ne copie que ce dossier (`COPY --from=build /install /usr/local`). Elle ne contient donc ni le cache de pip ni les fichiers de travail de l'installation. |
| Image de base | `python:3.12-slim` pour les deux étapes. |
| Utilisateur non root | `useradd --uid 10001`, puis `USER 10001` : si l'application est compromise, l'attaquant n'a pas les droits root dans le conteneur. |
| Serveur | `gunicorn -b 0.0.0.0:8000 wsgi:app`. Le bloc `app.run(debug=True)` de `wsgi.py` n'est jamais exécuté dans le conteneur. |
| Version | `ARG APP_VERSION` recopié dans `ENV APP_VERSION`, renvoyé par `/health`. |
| Base SQLite | `VINCITASKS_DB=/tmp/vincitasks.db` : l'utilisateur 10001 ne peut pas écrire dans `/app`, qui appartient à root. |
| HEALTHCHECK | Appel de `/health` en Python (`urllib`), car l'image slim ne contient ni `curl` ni `wget`. |

Deux choix d'ordre des instructions, pour profiter du cache des couches :
- `requirements.txt` est copié et installé avant le code : modifier le code ne relance pas l'installation des dépendances.
- `ARG`/`ENV APP_VERSION` sont déclarés le plus tard possible : la version change à chaque build et invaliderait sinon toutes les couches suivantes.

Le `.dockerignore` exclut notamment `.git`, `.venv`, `tests`, `*.db`, la documentation et les fichiers de CI : le contexte de build est plus léger et rien d'inutile ou de sensible n'entre dans l'image.

Test local : `/health` renvoie `{"status":"ok","version":"0.0.1-local"}`, `docker exec vt id` renvoie `uid=10001(appuser)` et le conteneur passe à l'état `healthy`.

![Test local : version, utilisateur non root, healthcheck](docs/captures/j2-test-local-recadree.png)

**Tailles des images**

| Image | Taille sur disque | Taille compressée (téléchargée) |
|---|---|---|
| `vincitasks:local` (`python:3.12-slim`) | 196 Mo | 47,3 Mo |
| `vincitasks:full` (`python:3.12`) | 1,62 Go | 416 Mo |

L'image complète est environ 8 fois plus lourde. Elle embarque des compilateurs, des en-têtes de développement et de nombreux paquets Debian dont l'application n'a pas besoin. Une image slim se télécharge et démarre plus vite, coûte moins en stockage, et présente moins de composants susceptibles de contenir des vulnérabilités.

![Comparaison des tailles](docs/captures/j2-tailles-images.png)

### TP 2A – Publication de l'image sur GHCR

Workflow `.github/workflows/cd.yml`, déclenché sur chaque push dans `main` et sur les tags `v*.*.*`. Job `Image Docker` :
- permissions retirées au niveau du workflow (`permissions: {}`), puis limitées à `contents: read` et `packages: write` pour ce seul job ;
- Buildx (`docker/setup-buildx-action@v3`), puis connexion à `ghcr.io` avec le jeton éphémère `GITHUB_TOKEN` (`docker/login-action@v3`), sans aucun secret stocké ;
- calcul des tags avec `docker/metadata-action@v5` : `sha-xxxxxxx` pour chaque commit, et la version semver (`1.0.0`) plus `latest` pour un tag de version ;
- build et publication avec `docker/build-push-action@v6`, avec `APP_VERSION` égal à la version calculée et le cache GitHub Actions (`cache-from: type=gha`, `cache-to: type=gha,mode=max`).

Lors du build du tag `v1.0.0`, les couches des dépendances et du code sont reprises du build précédent (`CACHED`). Seule la fin du Dockerfile, à partir de la version, est reconstruite : c'est l'effet direct du placement de `APP_VERSION` en fin de fichier.

![Premier build sur main](docs/captures/j2-cd-image-main.png)

![Couches reprises du cache lors du build du tag v1.0.0](docs/captures/j2-cache-build.png)

![Package GHCR avec les tags 1.0.0, latest et sha](docs/captures/j2-package-tags.png)

### TP 2A – Version 1.0.0 : tag et digest

Digest de l'image `1.0.0` : `sha256:e077bc7d622132ff32b16c79c46540441214cb046660e8c259ebe3a01c3a7192`.

![Digest de la version 1.0.0](docs/captures/j2-digest-1.0.0.png)

**Différence entre un tag et un digest.** Un tag est une étiquette lisible (`1.0.0`, `latest`) qui pointe vers une image et peut être déplacée vers une autre image à tout moment. Un digest est l'empreinte SHA-256 du contenu de l'image : il est immuable et désigne toujours exactement les mêmes octets.

Illustration observée sur ce dépôt : le tag `sha-c460262` désignait d'abord l'image construite sur `main` (version `sha-c460262`). Le build du tag `v1.0.0`, sur le même commit, l'a ensuite déplacé vers une nouvelle image (version `1.0.0`). Chaque digest, lui, désigne toujours la même image. La mention « OS / Arch 2 » du package correspond à l'image et à son attestation de provenance ajoutée par Buildx, pas à une seconde architecture.

### TP 2B – Environnements recette et production

| Environnement | Règles |
|---|---|
| `recette` | Aucun reviewer. Déploiements autorisés depuis la branche `main` et les tags `v*`. |
| `production` | Reviewer obligatoire : ERM-ops. « Prevent self-review » désactivé, car je travaille seul : sinon personne ne pourrait approuver. Contournement par les administrateurs désactivé, comme la liste de contournement vide du ruleset. Déploiements autorisés depuis `main` et les tags `v*`. |

![Environnement recette](docs/captures/j2-environnement-recette.png)

![Environnement production](docs/captures/j2-environnement-production.png)

### TP 2B – Déploiement par digest et test de fumée

- `.gitattributes` (`*.sh text eol=lf`) : les scripts sont stockés en LF et s'exécutent sur le runner Linux, même édités sous Windows.
- `scripts/deploy.sh` remplace le conteneur de l'environnement visé ; `scripts/smoke-test.sh` interroge `/health` jusqu'à 40 s et vérifie que la version renvoyée est celle attendue.
- Le job `image` expose deux sorties : la version et la référence immuable `ghcr.io/erm-ops/vincitasks@sha256:…`. Le nom du dépôt est mis en minuscules (`${GITHUB_REPOSITORY,,}`), comme l'exige le registre.
- `deploy-recette` (environnement `recette`) puis `deploy-production` (environnement `production`, après la recette) déploient cette référence par digest, lancent le test de fumée, et la production écrit un résumé : image, version, commit, auteur.

Déployer par digest garantit que la production reçoit exactement l'image construite et testée en recette, même si un tag est déplacé entre-temps.

| Job | Permissions | Justification |
|---|---|---|
| `image` | `contents: read`, `packages: write` | Lire le code, publier l'image |
| `deploy-recette`, `deploy-production` | `contents: read`, `packages: read` | Récupérer les scripts, télécharger l'image |
| `release` | `contents: write` | Créer la release |
| `rollback` | `contents: read`, `packages: read` | Récupérer les scripts, télécharger l'image |

Les valeurs dynamiques (version, image, entrée du rollback) passent par des variables d'environnement et ne sont jamais insérées directement dans les commandes.

![Attente d'approbation avant la production](docs/captures/j2-attente-approbation.png)

![Fenêtre d'approbation du déploiement en production](docs/captures/j2-resume-deploiement-1.png)

![Résumé du déploiement en production de la v1.1.0](docs/captures/j2-resume-deploiement.png)

### TP 2C – Release v1.1.0 et justification semver

Job `release` : exécuté uniquement sur les tags `v*` (`if: startsWith(github.ref, 'refs/tags/v')`), après le déploiement en production, avec la seule permission `contents: write`. La variable `GH_REPO` indique le dépôt à `gh`, car ce job ne clone pas le code.

La release v1.1.0 a été publiée automatiquement, avec des notes listant les PR #13, #14 et #15.

![Pipeline de la v1.1.0 : image, recette, production, release](docs/captures/j2-cd-v1.1.0.png)

![Release v1.1.0](docs/captures/j2-release-v1.1.0.png)

**Pourquoi un incrément mineur.** En versionnement sémantique (MAJEUR.MINEUR.CORRECTIF), on augmente le mineur quand on ajoute une fonctionnalité sans rien casser pour les utilisateurs existants. La v1.1.0 ajoute le filtre `GET /tasks?priorite=basse|normale|haute` (PR #15). Sans ce paramètre, `GET /tasks` se comporte exactement comme en 1.0.0, et aucune route n'est supprimée ni modifiée. Ce n'est pas un majeur, car rien n'est cassé. Ce n'est pas un correctif, car il s'agit d'une nouvelle fonctionnalité et non d'une correction.

Remarque : le sujet présente la v1.1.0 comme « contenant le champ priorité du jour 1 ». Dans ce dépôt, ce champ était déjà présent dans la 1.0.0, car le tag a été posé après la fusion du jour 1. Le filtre par priorité a donc été ajouté comme nouvelle fonctionnalité rétrocompatible, pour que l'incrément mineur corresponde réellement au contenu de la version.

![PR #15 : filtre par priorité, checks obligatoires au vert](docs/captures/j2-filtre-priorite.png)

### TP 2C – Workflow de retour arrière

`.github/workflows/rollback.yml`, déclenché manuellement (`workflow_dispatch`) avec une entrée obligatoire `version` :
1. il s'exécute dans l'environnement `production`, donc avec approbation ;
2. il vérifie que la version est au format `X.Y.Z`, ce qui bloque aussi toute tentative d'injection de commande ;
3. il tire `ghcr.io/erm-ops/vincitasks:<version>`, avec un échec explicite si elle n'existe pas ;
4. il retrouve le digest de cette image et la redéploie par digest ;
5. il lance le test de fumée sur cette version et écrit un résumé horodaté.

Vérification de l'échec explicite : avec la version `9.9.9`, le job s'arrête avec « L'image ghcr.io/erm-ops/vincitasks:9.9.9 n'existe pas dans le registre ».

![Échec explicite pour une version inexistante](docs/captures/j2-rollback-version-inexistante.png)

### TP 2C – Exercice d'incident et temps de restauration

Scénario : la 1.1.0 est déclarée défectueuse, retour à la 1.0.0.

| Étape | Heure |
|---|---|
| Décision et lancement du rollback | 11:52:51 |
| Test de fumée réussi en 1.0.0 | 11:53:50 |
| **Temps de restauration** | **59 s** |

L'heure de décision n'ayant pas été notée séparément, c'est l'heure de lancement du workflow qui sert de référence. Elle est déduite de la durée totale de l'exécution (59 s). Sur ces 59 s, le job lui-même ne dure que 12 s : le reste correspond surtout à l'attente de l'approbation manuelle.

L'image restaurée a le digest `sha256:e077bc7d…3a7192`, identique à celui relevé pour la 1.0.0 à l'étape 4 : c'est exactement la version validée qui est revenue en production.

![Rollback en attente d'approbation](docs/captures/j2-rollback-approbation.png)

![Résumé du retour arrière](docs/captures/j2-rollback-resume.png)

Dans un incident réel, le temps de restauration commence à la détection du problème, et non à la décision. Il faudrait donc y ajouter le temps de détection et de diagnostic.

**Deux idées pour le réduire :**
1. **Réduire l'attente d'approbation**, qui représente l'essentiel du temps mesuré. On peut désigner plusieurs approbateurs d'astreinte, notifiés immédiatement, ou créer un environnement dédié au rollback avec une règle allégée : revenir à une version déjà validée en production présente moins de risque qu'un nouveau déploiement.
2. **Automatiser le retour arrière.** Si le test de fumée échoue après un déploiement en production, le pipeline redéploie automatiquement le digest précédent. Avec un déploiement en bleu/vert, l'ancienne version reste démarrée à côté de la nouvelle, et le retour arrière se réduit à rebasculer le trafic, en quelques secondes.

Une surveillance avec alertes sur `/health` et sur le taux d'erreurs réduirait aussi le temps de détection, qui n'est pas mesuré dans cet exercice.

### Difficultés rencontrées (jour 2)

- Le premier déploiement en production est passé sans approbation : la case « Required reviewers » n'était pas cochée. Le « 1 protection rule » affiché ne correspondait qu'à la restriction de branches. Corrigé, puis exécution relancée : la production attend bien l'approbation.
- En collant des fichiers complets dans VS Code, le saut de ligne final a disparu. Ruff a signalé `W292` et, le lint étant un check obligatoire, la fusion de la PR #15 est restée bloquée jusqu'à la correction (`ruff check . --fix`). Le réglage « Insert Final Newline » de VS Code évite le problème.
- Sous PowerShell, `curl` est un alias d'`Invoke-WebRequest` : il faut appeler `curl.exe` pour le test local.
- Docker Desktop affiche deux tailles (sur disque et compressée) : les deux sont reportées.
- Incohérence du sujet sur le contenu de la v1.1.0, traitée par l'ajout d'une vraie fonctionnalité rétrocompatible.

### Ce que je retiens du jour 2

- Une image Docker est un artefact construit une seule fois, puis promu d'environnement en environnement. Identifiée par son digest, c'est exactement la même image qui passe en recette puis en production.
- Le versionnement sémantique communique l'impact d'un changement à ceux qui utilisent l'application. La release automatique en garde la trace, avec la liste des PR intégrées.
- La sécurité de la chaîne repose sur le moindre privilège (permissions par job, jeton éphémère, conteneur non root) et sur la validation des entrées, comme la version demandée au rollback.
- Un retour arrière ne vaut que s'il a été éprouvé. Mesuré à 59 s, son principal coût était l'attente de l'approbation manuelle, et non la technique.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
