# Rapport de TP – CI/CD M1

[![CI](https://github.com/ERM-ops/vincitasks/actions/workflows/ci.yml/badge.svg)](https://github.com/ERM-ops/vincitasks/actions/workflows/ci.yml) [![CD](https://github.com/ERM-ops/vincitasks/actions/workflows/cd.yml/badge.svg)](https://github.com/ERM-ops/vincitasks/actions/workflows/cd.yml) [![Release](https://img.shields.io/github/v/release/ERM-ops/vincitasks)](https://github.com/ERM-ops/vincitasks/releases)

| Élément | Valeur |
|---|---|
| Étudiant | Elyes ROUILLE |
| Module | CI/CD – M1, Mastère DevOps, Sup de Vinci 2026-2027 |
| Dépôt | https://github.com/ERM-ops/vincitasks |
| Application | VinciTasks, API Flask de gestion de tâches, avec une interface web depuis la v1.3.0 |
| Modalité | Travail individuel |
| Hébergement réel | Azure Container Apps, accès limité à mon adresse IP (hors sujet, voir la [dernière partie](#au-delà-du-sujet--déploiement-réel-sur-azure)) |

## Sommaire

1. [Synthèse](#synthèse)
2. [Jour 1 – Contrôle des changements et premier pipeline](#jour-1--contrôle-des-changements-et-premier-pipeline)
3. [Jour 2 – Build, versionnement et déploiement continu](#jour-2--build-versionnement-et-déploiement-continu)
4. [Jour 3 – Sécurité dans le pipeline](#jour-3--sécurité-dans-le-pipeline-secrets-sast-sca)
5. [Jour 4 – DAST, non-régression, performance du pipeline](#jour-4--dast-non-régression-performance-du-pipeline)
6. [Au-delà du sujet – Déploiement réel sur Azure](#au-delà-du-sujet--déploiement-réel-sur-azure)

## Synthèse

Au départ, le code de VinciTasks était poussé directement sur `main`, sans revue ni test automatique. Au terme des deux premiers jours, toute modification passe par une Pull Request validée par une CI obligatoire. Chaque fusion produit une image Docker versionnée, déployée automatiquement en recette, puis en production après approbation. Une procédure de retour arrière a été éprouvée : la version précédente a été restaurée en 59 secondes.

Après le rendu du jour 2, j'ai prolongé le travail en dehors du sujet. La v1.3.0, qui ajoute une interface web, tourne sur Azure Container Apps. Elle y est déployée par un workflow qui se connecte à Azure sans mot de passe (OIDC), et elle n'est joignable que depuis mon adresse IP.

Le jour 3 (partie A) applique au dépôt la PSSI du RSSI. Trois secrets ont été retirés du code. Leur détection est désormais automatique et bloquante, sur le poste et dans la CI. Les workflows ont été durcis, avec des droits minimaux et des actions épinglées. Dependabot suit les mises à jour.

La partie B ajoute au pipeline l'analyse du code, des dépendances et de l'image, et un inventaire des composants (SBOM). Ces contrôles sont obligatoires avant toute fusion. Sur le code actuel, ils échouent, comme attendu : 3 anomalies dans le code, 13 vulnérabilités dans les dépendances et 1 vulnérabilité haute dans l'image. Ils montrent aussi une faille du processus : le déploiement continu publie l'image sans attendre son analyse.

La partie C corrige ces problèmes. Chaque faille du code a son test de non-régression, écrit avant la correction. Les dépendances et l'image sont à jour, et les 7 contrôles obligatoires sont verts. Une matrice de conformité confronte chaque règle de la PSSI au pipeline : il reste à ajouter des tests dynamiques (R9) et à empêcher la publication d'une image avant son analyse (R5).

### Chiffres clés

| Mesure | Valeur |
|---|---|
| Push direct sur `main` | Refusé, administrateur compris |
| Pull Requests | 30, dont 29 fusionnées (la PR #11 a été fermée exprès : c'était la preuve du blocage), plus 12 PR de Dependabot : 4 fermées par Dependabot après les mises à jour du TP 3C, 8 en attente de revue |
| Tests automatisés | 21, dont 5 tests de non-régression de sécurité, exécutés sur Python 3.11 et 3.12 à chaque PR |
| Secrets écrits dans le code | 0 : 3 retirés au jour 3, contrôle à chaque commit et à chaque PR |
| Checks obligatoires avant fusion | 7 : lint, tests Python 3.11 et 3.12, secrets, Bandit, dépendances, image |
| Problèmes trouvés par le pipeline de sécurité | 3 anomalies dans le code (Bandit, confirmées par Semgrep), 13 vulnérabilités dans 4 dépendances, 1 vulnérabilité haute dans l'image. Tous corrigés au TP 3C. |
| Délai entre un push et la détection d'un test cassé | Environ 13 s |
| Taille de l'image | 196 Mo sur base slim, contre 1,62 Go avec l'image Python complète |
| Temps de restauration mesuré | 59 s, approbation comprise |
| Releases publiées par le pipeline | v1.1.0, v1.2.0, v1.3.0 |
| De l'ouverture d'une PR à la mise en ligne sur Azure (v1.3.0) | 13 min, trois approbations comprises |

```mermaid
flowchart TB
    subgraph CI["1. Intégration continue : chaque Pull Request vers main"]
        direction LR
        PR["Pull Request"] --> LINT["Lint<br/>ruff"]
        LINT --> T311["Tests<br/>Python 3.11"]
        LINT --> T312["Tests<br/>Python 3.12"]
        PR --> SECU["Sécurité<br/>secrets, Bandit,<br/>dépendances, image + SBOM"]
        PR -.-> SG["Semgrep<br/>rapport, non bloquant"]
        T311 --> MERGE["Fusion<br/>7 checks obligatoires verts"]
        T312 --> MERGE
        SECU --> MERGE
    end
    subgraph CD["2. Déploiement continu : push sur main ou tag vX.Y.Z"]
        direction LR
        IMG["Image Docker<br/>publiée sur GHCR"] --> REC["Recette<br/>digest + test de fumée"]
        REC --> APPRO{"Approbation"}
        APPRO --> PROD["Production<br/>digest + test de fumée"]
        PROD -->|"tags uniquement"| REL["Release GitHub"]
    end
    subgraph EXT["3. Hors sujet : hébergement réel"]
        direction LR
        AZ["Workflow manuel<br/>+ approbation"] --> ACA["Azure Container Apps<br/>accès limité par IP"]
    end
    CI --> CD
    RB["Retour arrière manuel<br/>version X.Y.Z"] --> CD
    CD -. "image versionnée" .-> EXT
```

### Rendus

| Tag | Date | Contenu |
|---|---|---|
| `rendu-jour1` | 30/11, 16h33 | État de `main` au moment du rendu du jour 1. Le rapport des TP 1B et 1C était alors dans la PR #10, ouverte mais pas encore fusionnée. |
| `rendu-jour1-complet` | 01/12 | Jour 1 complet, avec les étapes 12 et 13 du TP 1C. |
| `rendu-jour2` | 01/12 | Jour 2 complet : conteneurisation, déploiement continu, release et retour arrière. |
| `rendu-jour3a` | 02/12 | Jour 3, partie A : secrets retirés du code, détection gitleaks, workflows durcis, Dependabot. |
| `rendu-jour3` | 02/12 | Jour 3 complet : pipeline de sécurité, failles corrigées avec leurs tests, matrice de conformité PSSI. |

Les PR #19 à #22, postérieures au tag `rendu-jour2`, ajoutent un déploiement réel sur Azure et une interface web, hors sujet : voir [Au-delà du sujet](#au-delà-du-sujet--déploiement-réel-sur-azure).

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

> [!NOTE]
> **Choix liés au travail en solo**
> - 0 approbation obligatoire : GitHub n'autorise pas l'auteur d'une PR à l'approuver. Avec 1 approbation obligatoire, aucune PR ne pourrait être fusionnée.
> - « Require review from Code Owners » non activé, pour la même raison : je suis le seul code owner déclaré dans `.github/CODEOWNERS`.
> - Limite assumée : sans second relecteur, l'outil ne garantit pas le principe des « quatre yeux ». En équipe, je passerais à 1 approbation obligatoire et j'activerais la revue par les code owners.

![Ruleset protection-main : actif, liste de contournement vide, cible main](docs/captures/j1-rules.png)

*① ruleset `protection-main` actif · ② liste de contournement vide · ③ cible : `main`*

### TP 1A – Preuve du refus de push direct

Un commit poussé directement sur `main` est refusé par GitHub (`GH013: Repository rule violations`, « Changes must be made through a pull request »). Le commit local a ensuite été annulé avec `git reset --hard origin/main`.

![Refus du push direct sur main](docs/captures/j1-refus-push-direct.png)

*① commit fait directement sur `main` · ② refus `GH013` : les changements doivent passer par une Pull Request · ③ push rejeté*

### TP 1A – Contributions par Pull Request

- PR #1 (`chore/regles-contribution`) : ajout de `.github/CODEOWNERS` et du modèle de PR `.github/pull_request_template.md`.
- PR #2 (`feat/priorite-taches`) : ajout du champ `priorite` (basse, normale, haute ; normale par défaut ; réponse 400 si la valeur est invalide). Deux commits au format Conventional Commits, `feat:` puis `test:`. Trois tests ajoutés, soit 9 tests au total. Modèle de PR rempli. Fusion en merge commit pour garder les deux commits visibles dans l'historique.

![Tests, commits et push de la branche feat/priorite-taches](docs/captures/j1-pr-priorite-2.png)

*① 9 tests réussis · ② ruff : aucune erreur · ③ deux commits conventionnels, `feat:` puis `test:` · ④ branche publiée sur GitHub*

![PR #2 : modèle rempli, commits, commentaire et fusion](docs/captures/j1-pr-priorite.png)

*① PR #2 fusionnée · ② modèle de PR rempli · ③ deux commits `feat:` et `test:` · ④ fusion par merge commit · ⑤ commentaire de relecture*

Relecture : sans binôme, j'ai laissé un commentaire de validation sur la PR #2 depuis mon propre compte. Ce n'est pas une relecture indépendante : c'est la limite du travail en solo décrite plus haut.

### TP 1B – Premier pipeline d'intégration continue

Workflow `.github/workflows/ci.yml`, ajouté par la PR #6 :
- déclenché sur chaque Pull Request vers `main` et sur chaque push sur `main` ;
- permissions réduites à `contents: read` : le pipeline peut lire le dépôt mais rien y écrire ;
- un job `test` sur `ubuntu-latest` : récupération du code, Python 3.12, `pip install -r requirements-dev.txt`, `ruff check .`, puis `pytest --junitxml=rapport-tests.xml`.

Mesures (exécution #2, sur `main` après la fusion de la PR #6) : durée totale 13 s, dont 9 s pour le job `test`. L'étape `pip install` prend 3 s (relevée sur l'exécution #3, même workflow, sans cache). Une exécution ultérieure identique (#5) a pris 11 s au total et 7 s pour le job : les durées varient de quelques secondes d'une exécution à l'autre.

![Exécution sur main après la PR #6](docs/captures/j1b-run-main-resume.png)

*① exécution réussie en 13 s · ② job `test` : 9 s · ③ avertissement Node.js 20*

![Détail des étapes du job test et de leurs durées](docs/captures/j1b-pipeline-vert.png)

*① job `test` réussi en 9 s · ② installation des dépendances : 3 s · ③ lint, puis tests avec rapport JUnit*

Avertissement observé : « Node.js 20 is deprecated ». Les versions d'actions imposées par le sujet (`checkout@v4`, `setup-python@v5`, puis `upload-artifact@v4`) ciblent Node.js 20, que les runners GitHub ne fournissent plus : elles sont forcées à tourner sur Node.js 24. Elles fonctionnent, mais une mise à jour vers leurs versions majeures récentes est à prévoir.

### TP 1B – Analyse d'un échec volontaire

PR #7 : le commit `test: casse volontaire de test_health` fait attendre `"ko"` au lieu de `"ok"` à `test_health`.
- Le pipeline passe au rouge sur la PR. La cause apparaît dans les logs de l'étape pytest : `FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'` (1 test en échec, 8 réussis).
- La modification est annulée avec `git revert HEAD`. Cette commande crée un nouveau commit qui défait le précédent, sans réécrire l'historique. Le pipeline repasse au vert.
- La PR a été fusionnée après le revert : le code de `main` est inchangé, et la casse puis son annulation restent visibles dans l'historique.

![Commit qui casse test_health et push de la branche](docs/captures/j1b-casser_pipeline.png)

*① le test attend `"ko"` au lieu de `"ok"` · ② commit `test: casse volontaire de test_health` · ③ branche poussée*

![PR #7 en échec : CI / test (pull_request) Failing](docs/captures/j1b-casser_pipeline-2.png)

*① PR #7 ouverte · ② commit en échec · ③ check `CI / test` en échec après 9 s*

![Ligne de cause dans les logs](docs/captures/j1b-log-echec.png)

*① job `test` en échec · ② le test attend `"ko"`, l'API répond `"ok"` · ③ ligne de cause `FAILED` · ④ 1 test en échec, 8 réussis*

![git revert et push de l'annulation](docs/captures/j1b-casser_pipeline-correction.png)

*① le test attend de nouveau `"ok"` · ② `git revert` crée un commit d'annulation · ③ historique : la casse puis son annulation · ④ annulation poussée*

![Retour au vert après git revert](docs/captures/j1b-pr-vert-apres-revert.png)

*① exécution sur `main` après la PR #7 · ② succès en 11 s · ③ job `test` au vert*

**Combien de temps entre le push et la détection de l'échec ?** Environ 13 à 15 secondes : l'exécution en échec (#3) a duré 13 s, auxquelles s'ajoutent quelques secondes d'attente avant le démarrage.

**Pourquoi cette durée est-elle importante ?** Plus le retour est rapide, plus la correction est simple. Le développeur a encore son code en tête et n'a pas commencé autre chose. Un retour lent pousse au contraire à enchaîner sur une autre tâche, à empiler les modifications ou à fusionner sans attendre le résultat. Une erreur détectée tard coûte plus cher, car il faut retrouver le contexte et parfois défaire le travail des autres. Enfin, si le pipeline devient trop lent, l'équipe finit par le contourner : il perd alors son rôle de garde-fou.

### TP 1C – Deux jobs, matrice et artefact JUnit

PR #8 :
- Job `Lint (ruff)` sur Python 3.12.
- Job `Tests (Python 3.11 / 3.12)` : il ne démarre que si le lint réussit (`needs: lint`) et tourne sur deux versions de Python (matrice). `fail-fast: false` laisse les deux versions aller jusqu'au bout même si l'une échoue, ce qui permet de savoir si un problème est propre à une version.
- Archivage du rapport JUnit de chaque version avec `actions/upload-artifact@v4`, même en cas d'échec (`if: always()`). Chaque artefact porte la version de Python dans son nom (`rapport-tests-python-3.11`, `rapport-tests-python-3.12`) : en v4, deux artefacts d'une même exécution ne peuvent pas avoir le même nom.

Exécution #7, sur `main` après la fusion : durée totale 25 s, dont 8 s pour le lint, et 2 artefacts produits.

![Graphe lint puis tests en matrice](docs/captures/j1c-graphe-artefacts.png)

*① 25 s au total, 2 artefacts · ② trois jobs : lint et deux versions de Python · ③ le lint précède la matrice de tests*

![Artefacts JUnit, un par version de Python](docs/captures/j1c-artefacts-junit.png)

*① PR #8 fusionnée · ② un rapport JUnit par version de Python · ③ trois checks : lint et deux versions de Python*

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

*① job `Lint (ruff)` : 12 s · ② `setup-python` 2 s, `pip install` 4 s · ③ cache enregistré en fin de job (15 Mo)*

![Passage 2 : cache restauré](docs/captures/j1c-cache-passage2.png)

*① job `Lint (ruff)` : 13 s · ② `setup-python` : 4 s · ③ cache trouvé et restauré (environ 15 Mo) · ④ `pip install` : toujours 4 s*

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

Le lint est rendu obligatoire au même titre que les tests. Si le lint échoue, les jobs de tests sont « sautés ». Pour un job simple, GitHub compte un job sauté comme réussi : sans le lint dans la liste, une PR qui casse le style ne serait pas bloquée. Pour un job en matrice, le job sauté est rapporté sous son nom non développé (`Tests (Python ${{ matrix.python-version }})`) : les checks `Tests (Python 3.11)` et `Tests (Python 3.12)` restent alors « en attente » et bloquent aussi la fusion, mais sans en donner la raison. Rendre le lint obligatoire donne un blocage explicite, quelle que soit la forme du job de tests.

Preuve, PR #11 : un commit casse volontairement `test_health`. Ce commit a aussi retiré le saut de ligne final de `tests/test_tasks.py` : c'est donc le lint qui échoue en premier (`W292`), et les jobs de tests sont sautés. La fusion est bloquée par les trois checks obligatoires, marqués « Required » : `Lint (ruff)` en échec, `Tests (Python 3.11)` et `Tests (Python 3.12)` jamais rapportés. La PR a ensuite été fermée sans fusion.

![Fusion bloquée sur une PR en échec](docs/captures/j1c-merge-bloque.png)

*① PR #11 · ② commit de casse en échec · ③ `Lint (ruff)`, obligatoire, en échec · ④ `Tests (Python 3.11)` et `Tests (Python 3.12)`, obligatoires, jamais rapportés · ⑤ job de tests sauté · ⑥ bouton de fusion désactivé*

### Difficultés rencontrées (jour 1)

- Le premier commit a été poussé sans le préfixe `chore:`. Il n'est plus corrigeable, puisque le ruleset interdit de réécrire l'historique de `main`. Cela montre l'intérêt de vérifier un commit avant de le pousser.
- Après le refus du push direct, le commit de test restait en local : ma branche avait un commit d'avance sur `origin/main`. Il a fallu l'annuler avec `git reset --hard origin/main`.
- La première version de ce rapport contenait un en-tête dupliqué. Je l'ai corrigée par de nouvelles PR : `main` étant protégée, même une correction de documentation passe par une PR.
- La PR #7, prévue pour être fermée sans fusion, a été fusionnée. Ce n'est pas bloquant, car le revert annule la casse, mais l'historique de `main` contient ces deux commits.
- La PR #8 a été fusionnée avant l'ajout du cache. Son titre et sa description ont été corrigés ensuite, mais le message du commit de fusion garde le titre initial, qui mentionnait le cache et la concurrence.
- Le cache n'a pas réduit la durée du pipeline. Il a fallu comprendre ce qu'il contient réellement pour interpréter les mesures.
- Dans la PR #11, la casse volontaire a aussi supprimé le saut de ligne final du fichier de tests : c'est le lint, et non les tests, qui a bloqué la fusion. La preuve du blocage reste valable, et elle montre en plus le comportement des jobs de matrice sautés.

### Ce que je retiens du jour 1

- Le contrôle des changements tient parce que GitHub applique lui-même les règles : même l'administrateur du dépôt passe par une PR.
- Un pipeline n'a de valeur que s'il est obligatoire. Tant que les checks ne sont pas requis, une PR en échec reste fusionnable.
- Le premier maillon d'une chaîne de jobs doit lui aussi être obligatoire : un job sauté compte comme réussi, ou, dans une matrice, n'est jamais rapporté et laisse la PR en attente sans explication.
- Avec 13 s entre le push et la détection d'un test cassé, on corrige avant d'être passé à autre chose. Le cache, lui, n'a rien fait gagner sur ce projet : sans mesure, je l'aurais cru utile.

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

*① build avec `APP_VERSION=0.0.1-local` · ② `/health` renvoie la version passée au build · ③ processus lancé par l'utilisateur 10001, non root · ④ healthcheck : `healthy`*

**Tailles des images**

| Image | Taille sur disque | Taille compressée (téléchargée) |
|---|---|---|
| `vincitasks:local` (`python:3.12-slim`) | 196 Mo | 47,3 Mo |
| `vincitasks:full` (`python:3.12`) | 1,62 Go | 416 Mo |

L'image complète est environ 8 fois plus lourde. Elle embarque des compilateurs, des en-têtes de développement et de nombreux paquets Debian dont l'application n'a pas besoin. Une image slim se télécharge et démarre plus vite, coûte moins en stockage, et présente moins de composants susceptibles de contenir des vulnérabilités.

![Comparaison des tailles](docs/captures/j2-tailles-images.png)

*① image complète construite sur `python:3.12` · ② 1,62 Go (416 Mo compressés) contre 196 Mo (47,3 Mo) pour l'image slim*

### TP 2A – Publication de l'image sur GHCR

Workflow `.github/workflows/cd.yml`, déclenché sur chaque push dans `main` et sur les tags `v*.*.*`. Job `Image Docker` :
- permissions retirées au niveau du workflow (`permissions: {}`), puis limitées à `contents: read` et `packages: write` pour ce seul job ;
- Buildx (`docker/setup-buildx-action@v3`), puis connexion à `ghcr.io` avec le jeton éphémère `GITHUB_TOKEN` (`docker/login-action@v3`), sans aucun secret stocké ;
- calcul des tags avec `docker/metadata-action@v5` : `sha-xxxxxxx` pour chaque commit, et la version semver (`1.0.0`) plus `latest` pour un tag de version ;
- build et publication avec `docker/build-push-action@v6`, avec `APP_VERSION` égal à la version calculée et le cache GitHub Actions (`cache-from: type=gha`, `cache-to: type=gha,mode=max`).

Lors du build du tag `v1.0.0`, les couches des dépendances et du code sont reprises du build précédent (`CACHED`). Seule la fin du Dockerfile, à partir de la version, est reconstruite : c'est l'effet direct du placement de `APP_VERSION` en fin de fichier.

![Premier build sur main](docs/captures/j2-cd-image-main.png)

*① première exécution du CD, après la PR #12 · ② job `Image Docker` réussi en 40 s · ③ Buildx, connexion à GHCR, calcul des tags, build et publication*

![Couches reprises du cache lors du build du tag v1.0.0](docs/captures/j2-cache-build.png)

*① job `Image Docker` · ② import du cache GitHub Actions · ③ couches des dépendances et du code reprises du cache (`CACHED`)*

![Package GHCR avec les tags 1.0.0, latest et sha](docs/captures/j2-package-tags.png)

*① paquet public · ② « OS / Arch 2 » : l'image et son attestation de provenance · ③ commande de téléchargement · ④ tags `latest`, `1.0.0` et `sha-c460262`*

### TP 2A – Version 1.0.0 : tag et digest

Digest de l'image `1.0.0` : `sha256:e077bc7d622132ff32b16c79c46540441214cb046660e8c259ebe3a01c3a7192`.

![Digest de la version 1.0.0](docs/captures/j2-digest-1.0.0.png)

*① digest de l'image · ② tags portés par cette même image : `latest`, `1.0.0`, `sha-c460262`*

**Différence entre un tag et un digest.** Un tag est une étiquette lisible (`1.0.0`, `latest`) qui pointe vers une image et peut être déplacée vers une autre image à tout moment. Un digest est l'empreinte SHA-256 du contenu de l'image : il est immuable et désigne toujours exactement les mêmes octets.

Illustration observée sur ce dépôt : le tag `sha-c460262` désignait d'abord l'image construite sur `main` (version `sha-c460262`). Le build du tag `v1.0.0`, sur le même commit, l'a ensuite déplacé vers une nouvelle image (version `1.0.0`). Chaque digest, lui, désigne toujours la même image. La mention « OS / Arch 2 » du package correspond à l'image et à son attestation de provenance ajoutée par Buildx, pas à une seconde architecture.

### TP 2B – Environnements recette et production

| Environnement | Règles |
|---|---|
| `recette` | Aucun reviewer. Déploiements autorisés depuis la branche `main` et les tags `v*`. |
| `production` | Reviewer obligatoire : ERM-ops. « Prevent self-review » désactivé, car je travaille seul : sinon personne ne pourrait approuver. Contournement par les administrateurs désactivé, comme la liste de contournement vide du ruleset. Déploiements autorisés depuis `main` et les tags `v*`. |

![Environnement recette](docs/captures/j2-environnement-recette.png)

*① environnement `recette` · ② aucun relecteur obligatoire · ③ déploiement limité à `main` et aux tags `v*`*

![Environnement production](docs/captures/j2-environnement-production.png)

*① relecteur obligatoire : ERM-ops · ② « Prevent self-review » désactivé (travail en solo) · ③ pas de contournement pour les administrateurs · ④ déploiement limité à `main` et aux tags `v*`*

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

*① exécution en attente · ② demande d'approbation pour la production · ③ image construite, recette en cours, production en attente de validation*

![Fenêtre d'approbation du déploiement en production](docs/captures/j2-resume-deploiement-1.png)

*① production : validation d'ERM-ops requise · ② commentaire de validation · ③ approbation et lancement du déploiement*

![Résumé du déploiement en production de la v1.1.0](docs/captures/j2-resume-deploiement.png)

*① image, recette, production et release au vert · ② image déployée, désignée par son digest · ③ version vérifiée : 1.1.0 · ④ traçabilité : commit, auteur, déclencheur*

### TP 2C – Release v1.1.0 et justification semver

Job `release` : exécuté uniquement sur les tags `v*` (`if: startsWith(github.ref, 'refs/tags/v')`), après le déploiement en production, avec la seule permission `contents: write`. La variable `GH_REPO` indique le dépôt à `gh`, car ce job ne clone pas le code.

La release v1.1.0 a été publiée automatiquement, avec des notes listant les PR #13, #14 et #15.

![Pipeline de la v1.1.0 : image, recette, production, release](docs/captures/j2-cd-v1.1.0.png)

*① production approuvée · ② exécution déclenchée par le tag `v1.1.0`, réussie en 2 min 58 s · ③ image, recette, production, puis release*

![Release v1.1.0](docs/captures/j2-release-v1.1.0.png)

*① release `v1.1.0` publiée par le pipeline (github-actions) · ② notes générées à partir des PR #13, #14 et #15 · ③ comparaison avec la version précédente*

**Pourquoi un incrément mineur.** En versionnement sémantique (MAJEUR.MINEUR.CORRECTIF), on augmente le mineur quand on ajoute une fonctionnalité sans rien casser pour les utilisateurs existants. La v1.1.0 ajoute le filtre `GET /tasks?priorite=basse|normale|haute` (PR #15). Sans ce paramètre, `GET /tasks` se comporte exactement comme en 1.0.0, et aucune route n'est supprimée ni modifiée. Ce n'est pas un majeur, car rien n'est cassé. Ce n'est pas un correctif, car il s'agit d'une nouvelle fonctionnalité et non d'une correction.

> [!NOTE]
> Le sujet présente la v1.1.0 comme « contenant le champ priorité du jour 1 ». Dans ce dépôt, ce champ était déjà présent dans la 1.0.0, car le tag a été posé après la fusion du jour 1. Le filtre par priorité a donc été ajouté comme nouvelle fonctionnalité rétrocompatible, pour que l'incrément mineur corresponde réellement au contenu de la version.

![PR #15 : filtre par priorité, checks obligatoires au vert](docs/captures/j2-filtre-priorite.png)

*① PR #15 · ② commits `feat:`, `test:`, `docs:`, puis `style:` qui corrige le saut de ligne manquant (W292) · ③ trois checks obligatoires au vert · ④ fusion autorisée*

### TP 2C – Workflow de retour arrière

`.github/workflows/rollback.yml`, déclenché manuellement (`workflow_dispatch`) avec une entrée obligatoire `version` :
1. il s'exécute dans l'environnement `production`, donc avec approbation ;
2. il vérifie que la version est au format `X.Y.Z`, ce qui bloque aussi toute tentative d'injection de commande ;
3. il tire `ghcr.io/erm-ops/vincitasks:<version>`, avec un échec explicite si elle n'existe pas ;
4. il retrouve le digest de cette image et la redéploie par digest ;
5. il lance le test de fumée sur cette version et écrit un résumé horodaté.

Vérification de l'échec explicite : avec la version `9.9.9`, le job s'arrête avec « L'image ghcr.io/erm-ops/vincitasks:9.9.9 n'existe pas dans le registre ».

![Échec explicite pour une version inexistante](docs/captures/j2-rollback-version-inexistante.png)

*① retour arrière en échec · ② approbation donnée pour la production · ③ message explicite : l'image `9.9.9` n'existe pas*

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

*① retour arrière lancé à la main · ② demande d'approbation pour la production · ③ job en attente de validation*

![Résumé du retour arrière](docs/captures/j2-rollback-resume.png)

*① retour arrière réussi en 59 s, approbation comprise · ② job : 12 s · ③ version 1.0.0, même digest que la 1.0.0 d'origine · ④ test de fumée réussi à 11:53:50*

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
- Le retour arrière a été joué en conditions réelles : 59 s au total, dont 12 s de job. Le reste correspond surtout à l'attente de l'approbation manuelle.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

Le RSSI a publié une PSSI applicable aux développements (annexe A du sujet) et soupçonne la présence de secrets et de vulnérabilités dans le code. La partie A vise à le vérifier, puis à faire appliquer automatiquement les règles sur les secrets (R1) et sur le moindre privilège (R7) par le pipeline. La partie B étend le contrôle au code, aux dépendances et à l'image (R3 à R6), et rend ces analyses bloquantes. La partie C corrige les problèmes trouvés, ajoute des tests de non-régression et dresse la matrice de conformité.

### TP 3A – Synthèse et couverture de la PSSI

| Étape | Pull Request | Résultat |
|---|---|---|
| 1. Inventaire | – | 3 secrets dans `app/config.py`, présents depuis le premier commit. gitleaks en trouve 1, bandit 2, la relecture le 3e. |
| 2. Procédure | – | Révoquer d'abord, prévenir, remplacer, vérifier les accès, clore. Pas de réécriture de l'historique. |
| 3. Externaliser | #24 | Plus aucune valeur dans le code. `SECRET_KEY` est un secret de l'environnement `production`, transmis au conteneur et vérifié sans être affiché. |
| 4. Détection | #25 | gitleaks en pre-commit, sur chaque PR et chaque push, et en analyse complète chaque semaine. Check obligatoire. Push protection activée. |
| 5. Durcissement | #26 | Aucun droit par défaut dans les 5 workflows, jeton non conservé après le checkout, 9 actions épinglées par SHA. Secret révoqué listé dans `.gitleaksignore`. |
| 6. Dependabot | #27 | 12 PR de mise à jour ouvertes (pip, actions, Docker), observées et non fusionnées. |

Couverture de la PSSI (annexe A du sujet) à la fin de la partie A :

| Règle | État | Mise en œuvre | Preuves |
|---|---|---|---|
| R1 – Aucun secret dans le code ni l'historique, révocation sous 24 h | Couverte, avec un écart justifié | Secrets retirés du code (PR #24). Détection à chaque commit, PR et push, et sur tout l'historique chaque semaine. Push protection. La valeur révoquée reste dans l'historique : décision argumentée à l'étape 2. | Étapes 3 et 4 |
| R2 – Revue par une personne distincte, approbation tracée | Partielle | Chaque mise en production est approuvée et tracée (environnements `production` et `azure`). Pas de relecteur distinct : travail individuel, voir la dérogation ci-dessous. | Jour 2, étape 2B |
| R3 – Aucune vulnérabilité haute ou critique corrigeable en production | Amorcée | Dependabot propose les mises à jour. La mesure des vulnérabilités (SCA) relève de la partie B. | Étape 6 |
| R4 – Analyse de sécurité à chaque modification, bloquante dès la sévérité moyenne | Partielle | gitleaks tourne sur chaque PR et bloque la fusion. bandit n'est lancé qu'en local : ses 3 alertes moyennes ne bloquent encore rien (partie B). | Étape 4 |
| R5 – Image minimale, non root, analysée avant publication | Partielle | Image `python:3.12-slim`, utilisateur non root (jour 2). L'analyse de l'image reste à faire. | Jour 2, étape 2A |
| R6 – SBOM pour chaque version | À venir | – | – |
| R7 – Moindre privilège, secrets dans un coffre | Couverte | Droits du jeton limités job par job, jeton non conservé après le checkout, actions épinglées par SHA, identité Azure limitée à son groupe de ressources. Secrets dans les secrets d'environnement GitHub. | Étapes 3 et 5 |
| R8 – Dérogations justifiées, validées, 30 jours au plus | Appliquée | Dérogation à R2, ci-dessous. | – |
| R9 – Tests dynamiques en recette | À venir (jour 4) | – | – |
| R10 – Journaux et preuves conservés 90 jours | Couverte | Rétention des exécutions, journaux et artefacts réglée à 90 jours, le maximum proposé. Les rapports gitleaks sont archivés en artefact, les preuves sont versionnées dans ce dépôt. | Étape 5 |

> [!NOTE]
> **Dérogation à R2 (règle R8).** Le projet est mené seul : aucune autre personne ne peut relire les PR. Mesures compensatoires : 4 checks obligatoires avant toute fusion, modèle de PR rempli, approbation tracée de chaque mise en production. Validité demandée : 30 jours, jusqu'à la fin du module, sous réserve de validation par le RSSI.

### TP 3A – Étape 1 : inventaire des secrets

Deux outils, lancés à la racine du dépôt avant toute modification du code :
- `gitleaks git -v --redact` (gitleaks 8.30.1) analyse tout l'historique Git : 40 commits. L'option `--redact` masque la valeur des secrets trouvés, pour ne pas les recopier dans les preuves.
- `bandit -r app wsgi.py` (bandit 1.9.4) analyse le code Python actuel.

**Résultat de gitleaks**

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py`, ligne 10 (commit `33c4146`) | `generic-api-key` | Vrai secret | `STORAGE_SECRET_ACCESS_KEY` est la clé secrète d'accès au stockage : une valeur aléatoire de 40 caractères (entropie 5,13). Avec l'identifiant de la ligne 9, elle donne accès au compte de stockage. Elle est présente depuis le premier commit du dépôt. |

![Scan de l'historique Git par gitleaks](docs/captures/j3a-gitleaks-historique.png)

*① tout l'historique Git analysé, valeur du secret masquée par `--redact` · ② règle `generic-api-key`, entropie 5,13, `app/config.py` ligne 10 · ③ empreinte du résultat, reprise plus loin dans `.gitleaksignore` · ④ 40 commits analysés, 1 fuite (adresse e-mail de l'auteur masquée sur la capture)*

**Relecture complète de `app/config.py`**

gitleaks ne signale qu'une ligne, mais le fichier contient trois valeurs sensibles, juste sous le commentaire « TODO : sortir ces valeurs du code avant la mise en production » :

| Ligne | Variable | Détectée par | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|---|
| 8 | `SECRET_KEY` | bandit (B105) seulement | Vrai secret | Clé qui signe les cookies de session Flask : la connaître permet de fabriquer une session valide. |
| 9 | `STORAGE_ACCESS_KEY_ID` | Aucun des deux outils | À traiter comme un secret | Identifiant de la clé d'accès : seul, il ne suffit pas à s'authentifier, mais il désigne le compte et forme une paire avec la clé de la ligne 10. Il est renouvelé avec elle. |
| 10 | `STORAGE_SECRET_ACCESS_KEY` | gitleaks et bandit (B105) | Vrai secret | Voir le tableau précédent. |

**Résultat de bandit**

bandit remonte 5 alertes, dont deux B105 (« possible hardcoded password ») sur les lignes 8 et 10 de `app/config.py`. Les trois autres ne concernent pas les secrets et seront traitées avec l'analyse statique de la partie B : B104 (écoute sur toutes les interfaces dans `wsgi.py`), B608 (requête SQL construite par concaténation) et B506 (`yaml.load` non sécurisé).

![bandit : alertes B104 et B105](docs/captures/j3a-bandit-1.png)

*① analyse du code de l'application · ② B104 : écoute sur toutes les interfaces · ③ B105 : `SECRET_KEY`, ligne 8 · ④ ligne 9 : `STORAGE_ACCESS_KEY_ID`, non signalée · ⑤ B105 : `STORAGE_SECRET_ACCESS_KEY`, ligne 10 (valeurs floutées sur la capture)*

![bandit : alertes B608 et B506, bilan](docs/captures/j3a-bandit-2.png)

*① B608 : requête SQL construite par concaténation · ② B506 : `yaml.load` non sécurisé · ③ bilan : 2 alertes de sévérité basse, 3 de sévérité moyenne*

**Les deux outils trouvent-ils les mêmes choses ?** Non.

| Valeur | gitleaks | bandit (B105) |
|---|---|---|
| Ligne 8 : `SECRET_KEY` | Non | Oui |
| Ligne 9 : `STORAGE_ACCESS_KEY_ID` | Non | Non |
| Ligne 10 : `STORAGE_SECRET_ACCESS_KEY` | Oui | Oui |

Ils ne regardent pas la même chose :
- **gitleaks examine les valeurs.** Il cherche des formats connus (jetons GitHub, clés AWS…) et des chaînes assez aléatoires placées après un mot comme `key`, `secret` ou `token`. Il lit tous les fichiers et tout l'historique Git, quel que soit le langage.
- **bandit examine le code Python.** La règle B105 se déclenche quand une chaîne est affectée à une variable dont le nom évoque un mot de passe (`password`, `secret`, `token`…), quelle que soit la valeur. Il ne lit que le code actuel.

Ce qui explique chaque ligne :
- **Ligne 8.** bandit la signale à cause du nom `SECRET_KEY`. gitleaks l'écarte : sa règle générique ignore les valeurs qui contiennent un mot de sa liste de mots courants, et « super » en fait partie.
- **Ligne 9.** La règle AWS de gitleaks n'accepte, après `AKIA`, que les lettres et les chiffres 2 à 7 ; cet identifiant contient des 0 et des 1. Sa règle générique ne le retient pas non plus, car son entropie (3,41) est sous le seuil de 3,5. bandit ne le voit pas, car le nom de la variable ne contient aucun des mots qu'il surveille.
- **Ligne 10.** Les deux outils la trouvent, pour des raisons différentes : la valeur est aléatoire, et le nom contient `SECRET`.

Les deux outils sont donc complémentaires et aucun n'est exhaustif : la troisième valeur n'a été trouvée qu'en relisant le fichier. Leur périmètre diffère aussi : une fois le secret retiré du code, bandit ne le voit plus, alors que gitleaks continue de le trouver dans l'historique.

### TP 3A – Étape 2 : procédure de remédiation

Procédure que l'équipe appliquerait si ces secrets étaient réels. Dans ce TP, ils sont fictifs : leur révocation est simulée le 02/12/2026.

Le dépôt est public : il faut considérer que les secrets ont déjà été copiés. La priorité est donc de les rendre inutilisables, avant toute autre action.

| Ordre | Action | Qui | Délai |
|---|---|---|---|
| 1 | **Révoquer** les trois valeurs à la source : désactiver la clé d'accès du stockage (identifiant et clé secrète) chez le fournisseur, générer une nouvelle `SECRET_KEY`. Si le service ne peut pas être interrompu, créer d'abord la nouvelle clé de stockage, la déployer, puis désactiver l'ancienne dans la foulée. | Développeur qui découvre la fuite, avec le propriétaire du compte de stockage | Immédiat, au plus tard sous 24 h (règle R1) |
| 2 | **Prévenir** le RSSI dès la découverte, en parallèle de la révocation. Prévenir aussi le propriétaire du compte de stockage et l'équipe, qui doit cesser d'utiliser les anciennes valeurs. | Développeur, puis RSSI | Dès la découverte |
| 3 | **Remplacer et redéployer** : stocker les nouvelles valeurs dans un gestionnaire de secrets (secrets d'environnement GitHub, ou Azure Key Vault), retirer les valeurs du code, redéployer et vérifier le service. | Équipe de développement | Dans la foulée de la révocation |
| 4 | **Chercher un usage frauduleux** sur toute la période d'exposition, du premier commit public (30/11/2026) à la révocation. | Équipe, avec le RSSI | Sous 24 à 48 h |
| 5 | **Corriger la cause et clore** : contrôles automatiques (gitleaks en pre-commit et en CI, push protection), retour d'expérience court, preuves conservées au moins 90 jours (règle R10). | Équipe, validation par le RSSI | Après l'incident |

**Vérifier qu'aucun usage frauduleux n'a eu lieu (étape 4) :**
- journaux d'accès du fournisseur de stockage : requêtes signées avec l'identifiant exposé, adresses IP inconnues, listes ou téléchargements massifs, créations ou suppressions d'objets ;
- facturation du compte de stockage : pic de volume ou de requêtes ;
- alertes de secret scanning de GitHub sur le dépôt ;
- journaux de l'application : connexions ou sessions anormales. Changer la `SECRET_KEY` invalide de toute façon les cookies signés avec l'ancienne.

Si des données personnelles ont été consultées, le RSSI saisit le délégué à la protection des données, qui juge s'il faut notifier la CNIL dans les 72 heures (article 33 du RGPD).

**Faut-il réécrire l'historique Git ?**

| Critère | Analyse |
|---|---|
| **Ce que ça apporterait** | Le secret disparaît des futurs clones et de l'historique visible sur GitHub. gitleaks ne le signale plus. |
| **Risques** | Le secret est dans le premier commit : tous les commits du dépôt changeraient d'identifiant. Il faudrait forcer le push sur `main`, ce que le ruleset interdit, donc demander une dérogation (règle R8). Chaque clone et chaque branche devraient être refaits. Les tags (`rendu-*`, `v1.x`), les releases et les références citées dans ce rapport pointeraient vers des commits disparus. |
| **Ce que ça ne résout pas** | Le secret a été public depuis le 30/11 : il reste dans les clones et forks existants, dans les caches et archives, et dans les références des Pull Requests conservées par GitHub, que seul son support peut purger. Seule la révocation rend le secret inutilisable. |

Décision : pas de réécriture de l'historique. Les secrets sont révoqués et retirés du code. L'empreinte gitleaks du secret révoqué est ajoutée à `.gitleaksignore`, avec sa date de révocation : le contrôle reste ainsi bloquant pour toute nouvelle fuite.

### TP 3A – Étape 3 : externaliser les secrets

PR #24, deux commits : `fix: secrets lus depuis l'environnement`, puis `ci: SECRET_KEY transmise au conteneur de production`.

| Élément | Modification | Raison |
|---|---|---|
| `app/config.py` | Les trois valeurs sont lues avec `os.environ.get("NOM", "")` | Le code indique où trouver la valeur, sans la contenir |
| Environnement GitHub `production` | Secret d'environnement `SECRET_KEY`, généré avec `secrets.token_urlsafe(48)` | Valeur chiffrée, masquée dans les journaux, lisible seulement par un job de cet environnement, donc après approbation |
| `scripts/deploy.sh` | `docker run … -e SECRET_KEY` | Docker transmet au conteneur la variable de l'étape qui l'appelle. Sans valeur, en recette, la variable n'est pas créée. |
| `cd.yml` (job de production) et `rollback.yml` | `SECRET_KEY: ${{ secrets.SECRET_KEY }}` dans le bloc `env:` de la seule étape de déploiement | Les autres actions du job (checkout, connexion à GHCR) ne reçoivent pas la clé |
| Mêmes fichiers | Nouvelle étape : `docker exec … sh -c 'test -n "$SECRET_KEY"'` | Prouver que la clé est arrivée dans le conteneur sans jamais l'afficher. L'étape échoue si elle manque. |

Le sujet ne demande la clé que pour le déploiement du CD. Elle est aussi passée au retour arrière, qui déploie lui aussi en production : sans cela, une version restaurée tournerait sans clé.

![Secret SECRET_KEY dans l'environnement production](docs/captures/j3a-secret-production.png)

*① relecteur obligatoire pour la production : ERM-ops · ② déploiement limité à `main` et aux tags `v*` · ③ secret `SECRET_KEY` : seul son nom est affiché, jamais sa valeur*

Vérification en local après la modification : ruff ne signale rien, les 16 tests passent, et bandit ne remonte plus aucune alerte B105.

![Lint et tests après externalisation](docs/captures/j3a-tests-apres-externalisation-1.png)

*① fichiers modifiés · ② ruff : aucune erreur · ③ 16 tests réussis*

![bandit après externalisation](docs/captures/j3a-tests-apres-externalisation-2.png)

*① aucune alerte de sévérité basse : les deux B105 ont disparu. Restent 3 alertes moyennes (B104, B608, B506), traitées en partie B.*

![SECRET_KEY présente dans le conteneur de production](docs/captures/j3a-cd-secret-key.png)

*① CD déclenché par la fusion de la PR #24 · ② job de production · ③ étape de vérification, réussie · ④ message affiché : la clé est présente, sa valeur n'apparaît nulle part*

Limites :
- La recette n'a pas de `SECRET_KEY`, comme le demande le sujet. En situation réelle, chaque environnement aurait sa propre clé. Ici, l'effet est nul : l'application n'utilise pas de session Flask.
- L'application déployée sur Azure ne reçoit pas encore la clé. Il faudrait la déclarer comme secret de la Container App.

### TP 3A – Étape 4 : gitleaks en CI, en pre-commit et sur GitHub

PR #25, deux commits : `chore: hook pre-commit gitleaks`, puis `ci: detection des secrets avec gitleaks`.

**4.1 – Workflow `security.yml`**

Job `Secrets (gitleaks)`, avec `gitleaks/gitleaks-action` et `fetch-depth: 0` (tout l'historique est récupéré). Trois choix complètent le modèle du sujet :

| Choix | Raison |
|---|---|
| Déclenché sur PR, sur push dans `main`, à la main et chaque lundi | Les PR et les push analysent les nouveaux commits. Le lancement manuel et le lancement hebdomadaire analysent tout l'historique. |
| `permissions: {}`, puis `contents: read` et `pull-requests: read` pour le job ; commentaires automatiques désactivés | Lire le dépôt et la liste des commits d'une PR suffit. Écrire des commentaires demanderait `pull-requests: write`. |
| `GITLEAKS_VERSION: "8.30.1"` | Même moteur et mêmes règles qu'en local et dans le hook : un résultat se reproduit à l'identique |

**4.2 – Le job échoue-t-il alors que les secrets ont été retirés ?**

Cela dépend de ce qu'il analyse.

| Déclenchement | Ce que gitleaks analyse | Résultat |
|---|---|---|
| PR #25 | Les 2 commits de la PR (`a88426f^..9aa6f40`) | Vert |
| Push sur `main` après la fusion | Les commits poussés | Vert |
| Lancement manuel sur `main` | Tout l'historique (`git log --full-history --all`), 44 commits | **Rouge** : commit `33c4146`, `app/config.py`, ligne 10 |

Pourquoi : retirer une valeur du code crée un nouveau commit, mais ne modifie pas les anciens. Le commit `33c4146` contient toujours la clé, et gitleaks lit l'historique. Sur une PR, l'action n'analyse que les commits ajoutés, d'où le vert : c'est pour cela que l'analyse complète hebdomadaire est indispensable.

![Sur la PR, seuls les commits de la PR sont analysés](docs/captures/j3a-gitleaks-pr.png)

*① événement `pull_request` : la commande ne porte que sur la plage des commits de la PR · ② 2 commits analysés · ③ aucune fuite*

![Analyse complète de l'historique : échec sur le secret révoqué](docs/captures/j3a-gitleaks-historique-ci.png)

*① job en échec · ② analyse de tout l'historique · ③ `STORAGE_SECRET_ACCESS_KEY`, règle `generic-api-key`, `app/config.py` ligne 10 · ④ empreinte du résultat · ⑤ 44 commits analysés, 1 fuite (adresse e-mail masquée sur la capture)*

Le secret étant révoqué, son empreinte est ajoutée à `.gitleaksignore` (PR #26), avec sa date de révocation :

```text
# Clé secrète de stockage écrite dans app/config.py au premier commit du dépôt.
# Retirée du code par la PR #24, révoquée le 2026-12-02 (révocation simulée dans le cadre du TP 3A).
33c4146d36aca3d83c85ae0cd8f3eeab1f1ba322:app/config.py:generic-api-key:10
```

L'empreinte désigne un emplacement précis : commit, fichier, règle et ligne. La même valeur, ajoutée ailleurs, serait de nouveau signalée. Après la fusion, l'analyse complète relancée à la main est verte.

![Analyse complète après .gitleaksignore : aucune fuite](docs/captures/j3a-gitleaks-ignore-vert.png)

*① action gitleaks épinglée par SHA (étape 5) · ② lancement manuel : analyse de tout l'historique · ③ fichier `.gitleaksignore` trouvé · ④ empreinte du secret révoqué ignorée · ⑤ aucune fuite sur 46 commits*

**4.3 – Hook pre-commit**

```yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.30.1
    hooks:
      - id: gitleaks
```

`pre-commit` est ajouté à `requirements-dev.txt`. Après `pre-commit install`, chaque commit passe par gitleaks avant même de quitter le poste. Test avec un faux jeton GitHub (`ghp_` suivi de 36 caractères, valeur fictive) : le commit est refusé.

![Commit refusé par le hook pre-commit](docs/captures/j3a-precommit-refus.png)

*① hook installé · ② commit ordinaire : contrôle passé · ③ faux jeton écrit dans un fichier, indexé, puis commit tenté · ④ contrôle échoué · ⑤ règle `github-pat`, valeur masquée · ⑥ 1 fuite : le commit n'est pas créé*

**4.4 – Réglages GitHub**

- Secret Protection et Push protection activées : GitHub refuse aussi un push qui contient un secret d'un format connu.
- `Secrets (gitleaks)` ajouté aux checks obligatoires du ruleset `protection-main` : une PR qui introduit un secret ne peut plus être fusionnée (R4).

![Secret Protection et Push protection](docs/captures/j3a-secret-protection.png)

*① Secret Protection activée (le bouton propose de la désactiver) · ② Push protection activée*

![Quatre checks obligatoires](docs/captures/j3a-ruleset-gitleaks.png)

*① checks obligatoires avant fusion · ② branche à jour exigée · ③ nouveau check obligatoire : `Secrets (gitleaks)`*

### TP 3A – Étape 5 : durcir les workflows

PR #26. Les cinq workflows (`ci`, `cd`, `rollback`, `azure`, `security`) appliquent les mêmes règles.

| Mesure | Application | Risque couvert |
|---|---|---|
| `permissions: {}` au niveau du workflow | Aucun droit par défaut, puis les seuls droits nécessaires, job par job | Un job détourné ne peut pas écrire dans le dépôt ni publier une image |
| `persist-credentials: false` sur chaque `actions/checkout` | Aucun job ne pousse de code | Le jeton n'est plus conservé dans `.git/config`, où une étape suivante pourrait le lire |
| Actions épinglées par SHA complet, version en commentaire | Les 9 actions utilisées, pas seulement checkout et setup-python | Un tag peut être déplacé vers un autre code, pas un SHA. Une action compromise après coup n'entre pas dans le pipeline. |
| Pas de `${{ github.event.* }}` dans un `run:` | Recherche dans tous les workflows | Un titre de PR ou un nom de branche ne peut pas injecter de commande |

Droits accordés au jeton, job par job :

| Workflow | Job | Droits |
|---|---|---|
| `ci.yml` | Lint, Tests | `contents: read` |
| `cd.yml` | Image Docker | `contents: read`, `packages: write` |
| `cd.yml` | Recette, Production | `contents: read`, `packages: read` |
| `cd.yml` | Release | `contents: write` |
| `rollback.yml` | Retour arrière | `contents: read`, `packages: read` |
| `azure.yml` | Déploiement Azure | `contents: read`, `packages: read`, `id-token: write` |
| `security.yml` | Secrets (gitleaks) | `contents: read`, `pull-requests: read` |

Actions épinglées :

| Action | Version | SHA (début) |
|---|---|---|
| `actions/checkout` | v4.4.0 | `11d5960` |
| `actions/setup-python` | v5.6.0 | `a26af69` |
| `actions/upload-artifact` | v4.6.2 | `ea165f8` |
| `docker/setup-buildx-action` | v3.12.0 | `8d2750c` |
| `docker/login-action` | v3.7.0 | `c94ce9f` |
| `docker/metadata-action` | v5.10.0 | `c299e40` |
| `docker/build-push-action` | v6.19.2 | `10e90e3` |
| `azure/login` | v3.1.0 | `a641126` |
| `gitleaks/gitleaks-action` | v2.3.9 | `ff98106` |

La recherche de `github.event` renvoie deux résultats, tous deux conformes : `AUTEUR:` dans `cd.yml`, une variable d'environnement, et `github.event_name` dans la `concurrency` de `security.yml`. Aucun n'est dans un `run:`.

![Recherche de github.event et gitleaks en local](docs/captures/j3a-gitleaks-ignore-local.png)

*① deux occurrences de `github.event`, aucune dans une commande `run:` · ② en local aussi, `.gitleaksignore` est pris en compte : 44 commits, aucune fuite*

![Droits du jeton dans un job de la PR #26](docs/captures/j3a-permissions-jeton.png)

*① exécution de la PR #26 · ② droits du jeton pour le job de lint : lecture seule · ③ actions téléchargées par leur SHA*

Après la fusion, la CI, le CD jusqu'à la production et l'analyse complète sont verts. Les workflows manuels (`rollback`, `azure`) n'ont pas été relancés : seules leurs lignes `uses:` et leurs checkouts ont changé.

![Rétention à 90 jours et option d'épinglage obligatoire](docs/captures/j3a-retention-90j.png)

*① option qui imposerait l'épinglage par SHA à tout futur workflow : pas encore activée · ② exécutions, journaux et artefacts conservés 90 jours (R10)*

### TP 3A – Étape 6 : Dependabot

PR #27. Fichier `.github/dependabot.yml` :

| Écosystème | Fichiers surveillés | Fréquence | Préfixe des commits |
|---|---|---|---|
| `pip` | `requirements.txt`, `requirements-dev.txt` | Chaque lundi, 07:00 (Paris) | `build(deps)`, `build(deps-dev)` |
| `github-actions` | Workflows (SHA et commentaire de version) | Idem | `ci(deps)` |
| `docker` | `Dockerfile` | Idem | `build(deps)` |

Dès la fusion, Dependabot a ouvert 12 PR, de la #28 à la #39. Elles sont observées, pas fusionnées, comme le demande le sujet.

| Écosystème | PR | Contenu | CI |
|---|---|---|---|
| pip | 6 | Flask, Werkzeug, PyYAML, requests, pytest, ruff | Verte, sauf Flask |
| github-actions | 5 | setup-python v7, docker/login v4, docker/build-push v7, docker/metadata v6, gitleaks-action v3 | Verte |
| docker | 1 | `python:3.12-slim` vers `3.15-slim` | Verte |

![Les 12 PR ouvertes par Dependabot](docs/captures/j3a-dependabot-prs.png)

*① seule PR en échec : Flask 3.1.3 · ② autres mises à jour pip · ③ mises à jour des actions · ④ mise à jour de l'image de base*

Trois constats :

1. **Une mise à jour peut en bloquer une autre.** La PR Flask échoue dès `pip install` : Flask 3.1.3 exige `werkzeug>=3.1.0`, alors que `requirements.txt` fige `Werkzeug==3.0.3`. La mise à jour de Werkzeug existe, mais dans une autre PR (#38). Dependabot traite un paquet à la fois. Il faut fusionner Werkzeug d'abord (Dependabot met alors la PR Flask à jour), ou regrouper ces paquets avec `groups:` dans `dependabot.yml`.
2. **Une CI verte ne valide pas tout.** Les actions Docker ne servent que dans le CD, qui ne tourne pas sur une PR : leurs PR sont vertes sans les avoir exécutées. C'est pareil pour l'image `3.15-slim`, qu'aucun job ne construit sur une PR. Ces PR demandent une relecture, et un build Docker dans la CI des PR comblerait ce manque.
3. **Le nombre de PR est plafonné.** Les triangles d'avertissement de l'onglet Dependabot correspondent à « Dependabot cannot open any more pull requests » : la limite de PR ouvertes est atteinte. Jinja2, gunicorn et d'autres actions seront proposés quand des PR seront fermées.

Plusieurs PR changent de version majeure : pytest 8 vers 9, ruff 0.7 vers 0.17, setup-python 5 vers 7, gitleaks-action 2 vers 3, Python 3.12 vers 3.15. Chacune demande de lire les notes de version avant de fusionner. La partie B mesurera les vulnérabilités corrigées par ces mises à jour (R3).

![Conflit de dépendances sur la PR Flask](docs/captures/j3a-dependabot-flask-echec.png)

*① installation des dépendances en échec · ② pip ne peut pas installer les versions demandées · ③ cause : Werkzeug figé en 3.0.3, alors que Flask 3.1.3 exige 3.1.0 au moins · ④ résolution impossible*

![Fichiers surveillés par Dependabot](docs/captures/j3a-dependabot-graph.png)

*① dépendances Python · ② workflows GitHub Actions · ③ Dockerfile (les triangles signalent la limite de PR atteinte)*

![Limite de PR ouvertes atteinte](docs/captures/j3a-dependabot-limite.png)

*① dépendances Python · ② deux analyses arrêtées : « Dependabot cannot open any more pull requests »*

### Difficultés rencontrées (TP 3A)

- **Une commande collée dans un fichier.** Une commande `git commit` a été collée par erreur à la fin de `ci.yml`. `git status` l'a montré avant tout commit, et `git restore` a annulé la modification.
- **Un piège évité sur le faux jeton.** Sous Windows PowerShell, `Set-Content` écrit par défaut en UTF-16 : Git aurait traité le fichier comme binaire, et gitleaks n'aurait rien vu. D'où l'option `-Encoding ascii` dans la commande de test.
- **Un check rouge qui ne bloquait rien.** Après la fusion de la PR #25, le check `Secrets (gitleaks)` n'était pas encore obligatoire : une PR avec un secret serait restée fusionnable. Corrigé dans le ruleset.
- **Un check vert trompeur.** Le check vert sur la PR #25, alors que le secret est dans l'historique, ne se comprend qu'en lisant la plage de commits analysée dans le log.
- **Le conflit Flask / Werkzeug.** La seule PR de Dependabot en échec a montré la limite d'une mise à jour paquet par paquet.

### Ce que je retiens (TP 3A)

- Retirer un secret du code ne l'efface pas : il reste dans l'historique. Seule la révocation le rend inutilisable.
- Les outils de détection se complètent sans être exhaustifs : gitleaks lit les valeurs et l'historique, bandit le code Python actuel. Ni l'un ni l'autre n'a vu l'identifiant de la ligne 9.
- Un contrôle ne protège que s'il est obligatoire. Il faut aussi savoir ce qu'il analyse : sur une PR, gitleaks ne lit que les nouveaux commits.
- Le moindre privilège se règle au niveau de chaque job : droits du jeton, identifiants Git non conservés, actions figées par SHA.
- Dependabot automatise la veille, pas la décision : chaque mise à jour reste à relire, surtout quand la CI ne l'exécute pas.

### TP 3B – Synthèse et couverture de la PSSI

| Étape | Pull Request | Résultat |
|---|---|---|
| 7. Pipeline de sécurité | #41 | Cinq analyses en parallèle à chaque PR, à chaque push sur `main`, chaque lundi et à la demande. Résultats Semgrep dans Security › Code scanning, SBOM archivé 90 jours. |
| 8. Contrôles obligatoires | – (ruleset) | 7 checks requis sur `main`. Sur le code actuel, 3 des 4 jobs de sécurité bloquants échouent : 3 anomalies dans le code, 13 vulnérabilités dans les dépendances, 1 vulnérabilité haute dans l'image. |

Couverture de la PSSI à la fin de la partie B (les règles R1, R2, R8 et R9 sont inchangées depuis la partie A) :

| Règle | Contrôle ajouté | Résultat sur le code actuel |
|---|---|---|
| R3 – Aucune vulnérabilité haute ou critique corrigeable en production | Dépendances (pip-audit, Trivy) et image (Trivy) analysées à chaque PR, bloquantes | **Non conforme.** L'image contient une vulnérabilité haute corrigée par Debian (`libzstd1`), et cette image est en production. Les dépendances Python n'ont que des failles moyennes ou basses. |
| R4 – Analyse à chaque modification, bloquante dès la sévérité moyenne | Bandit bloquant dès « moyenne », Semgrep en rapport | **Non conforme.** 3 anomalies moyennes, que Semgrep confirme. Le contrôle, lui, est en place. |
| R5 – Image analysée avant publication | Analyse de l'image à chaque PR et à chaque push | **Partielle.** L'analyse ne conditionne pas la publication : le CD a publié et déployé l'image de la fusion #41 alors que son analyse échouait. |
| R6 – SBOM pour chaque version livrée | SBOM CycloneDX à chaque exécution, archivé 90 jours | **Partielle.** Le SBOM est rattaché à une exécution, pas à une version, et il est effacé après 90 jours. |
| R7 – Moindre privilège | Seul le job Semgrep reçoit un droit d'écriture, limité aux résultats d'analyse | Couverte |
| R10 – Conservation 90 jours | Journaux, rapports et SBOM conservés 90 jours | Couverte |

### TP 3B – Étape 7 : compléter `security.yml`

PR #41. Le workflow `Security` passe d'un job à cinq, indépendants et lancés en parallèle. Il tourne sur chaque PR vers `main`, à chaque push sur `main`, chaque lundi à 06:00 UTC (`0 6 * * 1`) et à la demande.

| Job (nom du check) | Outil | Configuration | Bloquant | Règle |
|---|---|---|---|---|
| `secrets` – Secrets (gitleaks) | gitleaks 8.30.1 | Inchangé (partie A) | Oui | R1 |
| `sast` – SAST (Semgrep) | Semgrep 1.187.0, image `semgrep/semgrep` | `semgrep scan --config p/python --config p/owasp-top-ten --sarif`, puis envoi du rapport SARIF à Code scanning | Non : rapport | R4 |
| `bandit` – SAST (Bandit) | Bandit 1.9.4 | `bandit -r app wsgi.py --severity-level medium` | Oui | R4 |
| `sca` – SCA (pip-audit, Trivy) | pip-audit 2.10.1, Trivy 0.70.0 | `pip-audit -r requirements.txt`, puis Trivy `fs` : sévérités HIGH et CRITICAL, failles sans correctif ignorées, code de sortie 1 | Oui | R3 |
| `image` – Image (Trivy, SBOM) | Trivy 0.70.0 | Build local de l'image, Trivy `image` avec les mêmes seuils, puis SBOM CycloneDX archivé 90 jours | Oui | R3, R5, R6 |

Le SARIF est le format standard de résultats d'analyse : GitHub l'affiche sous forme d'alertes dans Security › Code scanning. Le SBOM est l'inventaire des composants de l'image : paquets du système et bibliothèques Python, avec leurs versions.

Les nouveaux jobs suivent les règles de durcissement de la partie A :

| Job | Droits du jeton |
|---|---|
| SAST (Semgrep) | `contents: read`, `security-events: write` (publier les résultats) |
| SAST (Bandit), SCA, Image | `contents: read` |

| Composant | Version | Épinglage |
|---|---|---|
| `github/codeql-action/upload-sarif` | v4.39.5 | SHA `915412f` |
| `aquasecurity/trivy-action` | v0.36.0 | SHA `ed142fd` (fixe aussi la version de Trivy) |
| Image `semgrep/semgrep` | 1.187.0 | Digest `sha256:0c8dfa7…` |
| `bandit`, `pip-audit` | 1.9.4, 2.10.1 | `requirements-dev.txt`, suivi par Dependabot |

Écarts avec l'énoncé, tous volontaires :

| Énoncé | Choix retenu | Raison |
|---|---|---|
| `upload-sarif@v3` | v4, épinglée par SHA | GitHub a annoncé la dépréciation de la v3 pour décembre 2026. |
| `aquasecurity/trivy-action` | v0.36.0, épinglée par SHA | Le 19 mars 2026, 76 des 77 tags de cette action ont été réécrits pour voler les secrets des pipelines qui l'utilisaient (CVE-2026-33634). Un SHA ne peut pas être déplacé. La v0.36.0, publiée en avril, épingle elle-même ses dépendances par SHA. |
| Job dans le conteneur Semgrep | `docker run` de l'image officielle, fixée par digest | L'analyse tourne bien dans l'image officielle. Le checkout et l'envoi du SARIF restent sur le runner Ubuntu. |
| `pip-audit -r requirements.txt` | Option `--aliases on` en plus | Affiche les identifiants CVE en plus des identifiants PYSEC. |
| Trivy | `scanners: vuln` | Les secrets restent du ressort de gitleaks : pas de double alerte. |
| – | Trivy et le SBOM lancés même après un échec | Les deux rapports de dépendances et l'inventaire sont produits à chaque exécution. |

La PR #41 est rouge, et c'est le résultat attendu : les trois nouveaux jobs bloquants échouent sur le code actuel. Ils n'étaient pas encore obligatoires, la fusion restait donc possible. Les rendre obligatoires avant la fusion aurait bloqué la PR #41 elle-même.

![Checks de la PR #41 avant sa fusion](docs/captures/j3b-pr-checks-1.png)

*① 3 checks en échec, 6 réussis · ② les trois nouveaux jobs bloquants échouent sur le code actuel · ③ seuls les checks de la CI sont encore obligatoires · ④ fusion encore possible*

![Les 9 checks de la PR #41](docs/captures/j3b-pr-checks-2.png)

*① PR fusionnée · ② CI verte · ③ gitleaks et Semgrep verts · ④ Bandit, SCA et image en échec · ⑤ résultats Semgrep publiés dans Code scanning*

### TP 3B – Étape 8 : rendre les contrôles obligatoires

Les trois jobs bloquants rejoignent les quatre checks déjà requis dans le ruleset `protection-main`. Semgrep reste hors de la liste : il produit un rapport, conformément au sujet.

![Sept checks obligatoires sur main](docs/captures/j3b-ruleset-checks.png)

*① la branche doit être à jour avant la fusion · ② les 4 checks déjà obligatoires · ③ les 3 checks ajoutés : Bandit, SCA et image*

Le workflow a ensuite été lancé à la main sur `main` (commit `4641502`, exécution Security n°36). Il échoue en 46 secondes.

![Exécution manuelle sur main : échec](docs/captures/j3b-run-main-echec.png)

*① lancement manuel sur `main`, statut Failure · ② les trois jobs bloquants en échec ; gitleaks et Semgrep sont verts*

**Problèmes dans le code**

| Outil | Règle | Fichier | Sévérité | Problème |
|---|---|---|---|---|
| Bandit | B608 `hardcoded_sql_expressions` (CWE-89) | `app/routes.py:123` | Moyenne | Requête SQL construite en concaténant le paramètre `q` : injection SQL |
| Semgrep | `python.flask.security.injection.tainted-sql-string` | `app/routes.py:123` | Error | Même problème, relevé en suivant la donnée de `request.args` jusqu'à la requête |
| Bandit | B506 `yaml_load` (CWE-20) | `app/routes.py:131` | Moyenne | `yaml.load` avec `yaml.Loader` sur le corps de la requête : un document YAML peut créer des objets Python arbitraires |
| Semgrep | `python.lang.security.deserialization.avoid-pyyaml-load` | `app/routes.py:131` | Error | Même problème |
| Bandit | B104 `hardcoded_bind_all_interfaces` (CWE-605) | `wsgi.py:6` | Moyenne | Serveur de développement à l'écoute sur toutes les interfaces, avec `debug=True` |
| Semgrep | `python.flask.security.audit.app-run-param-config.avoid_app_run_with_bad_host` | `wsgi.py:6` | Warning | Même problème |
| Semgrep | `package_managers.dependabot.dependabot-missing-cooldown` | `.github/dependabot.yml`, lignes 6, 20 et 33 | Warning | Aucun délai avant de proposer une version qui vient de sortir (option `cooldown`) |

**Vulnérabilités des dépendances (pip-audit)**

pip-audit affiche 25 lignes, dont des doublons : 13 vulnérabilités distinctes dans 4 paquets. Il ne donne pas de sévérité ; celles du tableau viennent de la GitHub Advisory Database.

| Paquet | Version | CVE | Sévérité | Corrigé en |
|---|---|---|---|---|
| Flask | 3.0.3 | CVE-2026-27205 | Basse | 3.1.3 |
| Werkzeug | 3.0.3 | CVE-2024-49766, CVE-2024-49767 | Moyenne | 3.0.6 |
| Werkzeug | 3.0.3 | CVE-2025-66221 | Moyenne | 3.1.4 |
| Werkzeug | 3.0.3 | CVE-2026-21860 | Moyenne | 3.1.5 |
| Werkzeug | 3.0.3 | CVE-2026-27199 | Moyenne | 3.1.6 |
| Werkzeug | 3.0.3 | CVE-2026-102598 | Moyenne | 3.1.9 |
| Jinja2 | 3.1.4 | CVE-2024-56201, CVE-2024-56326 | Moyenne | 3.1.5 |
| Jinja2 | 3.1.4 | CVE-2025-27516 | Moyenne | 3.1.6 |
| requests | 2.31.0 | CVE-2024-35195 | Moyenne | 2.32.0 |
| requests | 2.31.0 | CVE-2024-47081 | Moyenne | 2.32.4 |
| requests | 2.31.0 | CVE-2026-25645 | Moyenne | 2.33.0 |

Cinq des six failles de Werkzeug portent sur `safe_join()` et ne concernent que Windows. L'application tourne dans un conteneur Linux : elles ne sont pas exploitables ici, mais pip-audit les compte, car il ne connaît pas le contexte d'exécution.

Trivy, réglé sur les seuils de R3 (haute ou critique, avec correctif), ne trouve rien dans `requirements.txt`.

**Vulnérabilité de l'image (Trivy)**

| Composant | Version installée | CVE | Sévérité | Corrigé en |
|---|---|---|---|---|
| `libzstd1`, paquet Debian 13.8 de l'image de base `python:3.12-slim` | 1.5.7+dfsg-1 | CVE-2026-124851 | Haute | 1.5.7+dfsg-1+deb13u1 |

Aucune bibliothèque Python de l'image n'atteint le seuil haute ou critique.

![Bandit : trois anomalies moyennes](docs/captures/j3b-bandit.png)

*① B104 : écoute sur toutes les interfaces · ② B608 : injection SQL · ③ B506 : `yaml.load` non sûr · ④ bilan : 3 anomalies moyennes · ⑤ le job échoue*

![Semgrep : 6 résultats](docs/captures/j3b-semgrep.png)

*① image Semgrep téléchargée par son digest · ② règles appliquées par langage · ③ 6 résultats (Semgrep les dit « blocking », mais sans l'option `--error` le job reste vert) · ④ 253 règles sur 29 fichiers · ⑤ résultats envoyés à Code scanning*

![pip-audit : 13 vulnérabilités dans 4 paquets](docs/captures/j3b-pip-audit.png)

*① 25 lignes, 4 paquets · ② chaque faille a une version corrigée (colonne Fix Versions) · ③ le job échoue · ④ l'étape Trivy suivante est verte*

![Trivy sur les fichiers du dépôt : rien à signaler](docs/captures/j3b-trivy-fs.png)

*① `requirements.txt` analysé : aucune faille haute ou critique corrigeable · ② « 0 » signifie : rien trouvé*

![Trivy sur l'image : une vulnérabilité haute](docs/captures/j3b-trivy-image.png)

*① bibliothèques Python de l'image : 0 · ② système Debian 13.8 : 1 faille haute · ③ `libzstd1`, corrigée par Debian · ④ le job échoue · ⑤ le SBOM est quand même produit et archivé*

![SBOM archivé en artefact](docs/captures/j3b-sbom-artefact.png)

*① rapport SARIF de gitleaks, archivé par l'action · ② SBOM CycloneDX de l'image, conservé 90 jours*

**Security › Code scanning**

Les 6 résultats Semgrep apparaissent comme alertes ouvertes sur `main`. Ils ont été détectés dès la PR #41, avant la fusion.

![Alertes Code scanning sur main](docs/captures/j3b-code-scanning.png)

*① 6 alertes ouvertes sur `main` · ② deux alertes « Error » dans `app/routes.py` · ③ `app.run` sur toutes les interfaces · ④ `dependabot.yml` sans délai de `cooldown`*

![Détail de l'alerte d'injection SQL](docs/captures/j3b-code-scanning-alerte.png)

*① alerte n°4, ouverte sur `main` · ② ligne 123 et explication de la règle · ③ sévérité Error · ④ classement OWASP (A03:2021 Injection) et CWE · ⑤ détectée sur le commit de fusion de test de la PR #41*

### TP 3B – Analyse des résultats

1. **Bandit et Semgrep se recoupent.** Les trois anomalies du code sont trouvées par les deux outils. Semgrep suit la donnée depuis `request.args` jusqu'à la requête SQL et classe l'injection en « Error ». Bandit voit seulement une chaîne SQL construite par concaténation, avec une confiance basse. Semgrep lit aussi les fichiers de configuration : il est le seul à relever l'absence de `cooldown` dans `dependabot.yml`, une protection directement liée à l'attaque contre trivy-action. Comme Semgrep ne bloque pas, une anomalie qu'il serait le seul à voir passerait la fusion.

2. **Les deux outils du job SCA n'appliquent pas la même règle.** Trivy est réglé sur R3 : haute ou critique, avec correctif. Il ne trouve rien. pip-audit n'a pas de seuil de sévérité : il bloque sur les 12 failles moyennes et la faille basse. Le job échoue donc à cause de pip-audit seul, avec une exigence plus stricte que R3. Pour la partie C, deux voies : mettre à jour les quatre paquets, ou ignorer certaines failles avec `--ignore-vuln`, une justification et une durée de validité (R8). Ici, la mise à jour coûte moins cher : Dependabot propose déjà Werkzeug 3.1.9 (#38), Flask 3.1.3 (#39) et requests 2.34.2 (#36). Jinja2 manque, à cause de la limite de 5 PR ouvertes.

3. **L'image échoue à cause de son système, pas du code.** La faille est dans un paquet Debian de l'image de base. Debian l'a corrigée : reconstruire l'image sur une base à jour suffit. Épingler l'image de base par digest permettrait ensuite à Dependabot de proposer chaque mise à jour de sécurité.

4. **La publication n'attend pas l'analyse (R3, R5).** Les checks obligatoires bloquent les PR, pas le CD. À la fusion de la PR #41, le CD a publié l'image et l'a déployée jusqu'en production (exécution CD n°22, verte), alors que l'analyse du même commit échouait (exécution Security n°24). L'image en production contient donc la faille haute de `libzstd1`. Il faudra analyser l'image dans le CD, avant de la publier.

5. **Le SBOM suit les exécutions, pas les versions (R6).** Il est produit à chaque exécution et effacé après 90 jours. Aucune release n'a le sien. Il faudrait le joindre à la release ou à l'image au moment du tag.

6. **Plus rien ne peut être fusionné avant les corrections.** Dependabot a mis à jour 11 de ses 12 PR, et toutes sont rouges. La 12e (image de base) n'a pas été relancée : elle attend des checks qui n'ont jamais tourné sur elle, et reste donc bloquée elle aussi. La PR Werkzeug (#38) corrige 6 failles, mais reste bloquée : les échecs de Bandit et de l'image ne dépendent pas d'elle. Les corrections de la partie C devront rendre les trois jobs verts ensemble. Ce rapport attend lui aussi ces corrections pour être fusionné.

![PR Dependabot bloquée par les checks obligatoires](docs/captures/j3b-pr-bloquee.png)

*① mise à jour de Werkzeug proposée par Dependabot · ② les trois jobs de sécurité, désormais obligatoires, sont en échec · ③ fusion impossible (la PR attend aussi la revue du propriétaire du code)*

### Difficultés rencontrées (TP 3B)

- **Une version indiquée par le sujet en fin de vie.** `upload-sarif@v3` est dépréciée ce mois-ci. J'ai pris la v4 et l'ai signalé dans la PR.
- **Choisir une version sûre de trivy-action.** Après l'attaque de mars 2026, n'importe quel tag ancien pouvait pointer vers du code malveillant. J'ai vérifié l'avis de sécurité de l'éditeur avant de retenir la v0.36.0, puis je l'ai épinglée par SHA.
- **Une erreur de prévision.** J'attendais un échec de l'image à cause des bibliothèques Python. C'est un paquet du système Debian qui le provoque : il a fallu lire le rapport plutôt que supposer.
- **L'ordre des opérations.** Rendre les checks obligatoires avant de fusionner la PR #41 l'aurait bloquée. Il fallait fusionner d'abord, puis modifier le ruleset.
- **Un réglage caché.** Dans le ruleset, la liste des checks requis est repliée sous « Show additional settings ».

### Ce que je retiens (TP 3B)

- Chaque outil applique sa propre règle : pip-audit bloque sur toute faille connue, Trivy seulement au-dessus d'un seuil. Il faut vérifier que la configuration correspond à la règle visée.
- Une image hérite des failles de son système de base. Analyser le code et les dépendances ne suffit pas.
- Un check obligatoire protège la branche, pas la production : le CD doit attendre l'analyse.
- L'épinglage par SHA a une raison concrète : en mars 2026, un scanner de sécurité a lui-même servi à voler des secrets.
- Deux outils SAST qui se recoupent donnent plus de confiance dans un résultat, et Semgrep, qui suit la donnée, en explique mieux la gravité.

### TP 3C – Synthèse

| Étape | Pull Request | Résultat |
|---|---|---|
| 9. Corriger le code | #43 | 3 failles corrigées. 5 tests de sécurité ajoutés, écrits avant la correction : 4 échouaient sur l'ancien code, tous passent sur le nouveau. |
| 10. Dépendances | #43 | 4 paquets mis à jour. pip-audit ne trouve plus aucune vulnérabilité. |
| Image | #43 | Correctifs de sécurité Debian appliqués à la construction : l'analyse de l'image ne trouve plus rien. |
| 11. Exception | #43 | `.trivyignore` documenté. Aucune exception réelle n'a été nécessaire. |
| 12. Matrice PSSI | – | Les 10 règles, avec contrôle, emplacement, preuve et limite. R9 n'est pas couverte. |

Les 7 checks obligatoires de la PR #43 sont verts. Après sa fusion, les 6 alertes Code scanning sont fermées et l'image corrigée remplace en production celle qui contenait la faille de `libzstd1`.

### TP 3C – Étape 9 : corriger le code, test d'abord

Méthode : les tests sont écrits et commités avant la correction. L'historique de la PR #43 en garde la trace :

| Commit | Contenu | Tests de sécurité |
|---|---|---|
| `dc8dcae` | `tests/test_security.py` seul | 4 échecs, 1 réussite |
| `3345e9b` | Correction du code | 5 réussites |
| `c8465da` | Dépendances, image, exception, Dependabot | 5 réussites |

| Faille | Test de non-régression | Résultat sur l'ancien code | Correction |
|---|---|---|---|
| Injection SQL dans `/tasks/search` (B608) | `test_recherche_injection_sql_ne_renvoie_rien` : `?q=' OR '1'='1` ne doit renvoyer aucune tâche | Toutes les tâches sont renvoyées | Requête paramétrée |
| Même faille, effet de bord | `test_recherche_avec_apostrophe` : chercher « l'audit » doit trouver la tâche | Erreur SQL : l'apostrophe ferme la chaîne | Requête paramétrée |
| `yaml.load` non sûr dans `/tasks/import` (B506) | `test_import_yaml_refuse_les_objets_python` : un document `!!python/object/apply:os.system` doit être refusé (400) | Commande exécutée, réponse 201 | `yaml.safe_load`, réponse 400 si le document est refusé ou n'est pas une liste |
| Serveur de développement exposé (B104) | `test_serveur_de_developpement_sans_debug_ni_ecoute_globale` : ni `debug=True`, ni écoute sur toutes les interfaces | `0.0.0.0` et `debug=True` | `127.0.0.1` et `debug=False` |

Le cinquième test, `test_import_yaml_liste_de_taches`, vérifie que l'import d'une liste YAML ordinaire fonctionne toujours : il passe avant et après la correction.

Le test du serveur intercepte `Flask.run` au lieu de lancer le serveur : il exécute `wsgi.py` comme un script et vérifie les paramètres reçus.

Les deux corrections principales :

```python
# Avant : la saisie est collée dans le texte de la requête
query = "SELECT * FROM tasks WHERE title LIKE '%" + q + "%'"
rows = get_db().execute(query).fetchall()

# Après : la saisie est transmise comme une valeur, jamais interprétée comme du SQL
rows = get_db().execute(
    "SELECT * FROM tasks WHERE title LIKE ? ORDER BY id", (f"%{q}%",)
).fetchall()
```

```python
# Avant : yaml.Loader peut construire n'importe quel objet Python, donc exécuter une commande
data = yaml.load(request.get_data(as_text=True), Loader=yaml.Loader)

# Après : safe_load ne construit que des types simples ; un document refusé renvoie 400
try:
    data = yaml.safe_load(request.get_data(as_text=True))
except yaml.YAMLError:
    return jsonify(error="Document YAML invalide ou non autorisé"), 400
```

![Tests de sécurité avant correction : 4 échecs](docs/captures/j3c-tests-echec.png)

*① tests de sécurité lancés sur l'ancien code · ② l'import d'un document piégé est accepté (201 au lieu de 400) · ③ le serveur de développement tourne avec `debug=True` · ④ 4 tests en échec, dont l'erreur SQL provoquée par une simple apostrophe*

![Tests après correction : 21 réussis en CI](docs/captures/j3c-tests-succes.png)

*① tests lancés par la CI sur la PR #43 · ② 21 tests : 16 existants, 5 de sécurité · ③ les 5 tests de sécurité passent · ④ 21 réussis*

Bandit ne signale plus aucune anomalie, et Semgrep a fermé ses alertes sur `routes.py` et `wsgi.py`.

### TP 3C – Étape 10 : mettre à jour les dépendances

| Paquet | Avant | Après | Vulnérabilités corrigées |
|---|---|---|---|
| Flask | 3.0.3 | 3.1.3 | 1 |
| Werkzeug | 3.0.3 | 3.1.9 | 6 |
| Jinja2 | 3.1.4 | 3.1.6 | 3 |
| requests | 2.31.0 | 2.34.2 | 3 |

Choix faits :
- **Les dernières versions publiées**, celles que proposait Dependabot. Flask et Werkzeug sont mis à jour ensemble : c'est ce qui bloquait la PR Dependabot de Flask au TP 3A.
- **gunicorn reste en 22.0.0.** Aucun outil ne le signale, et j'ai vérifié que sa faille connue la plus récente (CVE-2024-6827) concerne les versions antérieures à la 22.0.0.
- **PyYAML reste en 6.0.2.** Aucune vulnérabilité connue : sa mise à jour reste dans la PR Dependabot #37, à traiter à part.

Les 21 tests passent avec les nouvelles versions, sur Python 3.11 et 3.12 en CI. Dependabot a fermé de lui-même ses PR devenues inutiles : Flask (#39), Werkzeug (#38) et requests (#36). Il a aussi fermé la PR #28 (image Python 3.15), avec le message « python is up-to-date now ».

![pip-audit : aucune vulnérabilité](docs/captures/j3c-pip-audit.png)

*① pip-audit sur les nouvelles versions : aucune vulnérabilité connue · ② l'analyse Trivy du dépôt est verte elle aussi*

**L'image.** La faille de `libzstd1` vient de l'image de base `python:3.12-slim`, pas encore reconstruite avec le correctif publié par Debian (DSA-6657-1). Le Dockerfile applique donc les mises à jour de sécurité Debian dans l'image finale :

```dockerfile
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
```

![Analyse de l'image corrigée : aucune vulnérabilité haute ou critique](docs/captures/j3c-trivy-image.png)

*① système de l'image : Debian 13.8 · ② paquets Debian : 0 vulnérabilité haute ou critique · ③ bibliothèques Python : 0*

### TP 3C – Étape 11 : documenter une exception

Après les corrections, aucune vulnérabilité haute ou critique ne reste sans correctif : aucune exception réelle n'est nécessaire. Le fichier `.trivyignore` documente donc le format avec une exception fictive, sans effet, puisque son identifiant n'existe pas :

```text
# Exception FICTIVE, pour montrer le format. L'identifiant n'existe pas : la ligne n'a aucun effet.
#   Identifiant   : CVE-0000-0000
#   Composant     : libexemple1, paquet Debian de l'image de base python:3.12-slim
#   Justification : aucun correctif publié par Debian ; la fonction vulnérable (décompression
#                   d'archives) n'est jamais appelée par VinciTasks ; la vulnérabilité est
#                   réexaminée par l'analyse planifiée de chaque lundi.
#   Validé par    : RSSI VinciTasks (validation fictive, TP 3C)
#   Ouverte le    : 2026-12-02
#   Expire le     : 2027-01-01 (30 jours)
CVE-0000-0000 exp:2027-01-01
```

L'option `exp:` est appliquée par Trivy lui-même : passé la date, la ligne est ignorée et la vulnérabilité redevient bloquante. La limite de 30 jours de la règle R8 ne dépend donc pas d'un rappel manuel.

### TP 3C – Résultat : un pipeline vert

![PR #43 : les 9 checks sont verts](docs/captures/j3c-pr-verte.png)

*① les tests avant la correction, puis la correction, puis les dépendances · ② tous les checks sont verts · ③ les 7 checks obligatoires · ④ fusion autorisée*

![Code scanning : les 6 alertes sont fermées](docs/captures/j3c-code-scanning-ferme.png)

*① plus aucune alerte ouverte sur `main` · ② les 6 alertes Semgrep sont fermées comme corrigées (« closed as fixed »)*

Le délai `cooldown` de 7 jours ajouté à `dependabot.yml` ferme les trois alertes Semgrep restantes. Une nouvelle version n'est proposée qu'une semaine après sa publication, le temps qu'une version piégée soit repérée et retirée. Les mises à jour de sécurité ne sont pas retardées.

### TP 3C – Étape 12 : matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| **R1** – Aucun secret dans le code ni l'historique, révocation sous 24 h | gitleaks, et Push protection de GitHub | Hook pre-commit sur le poste ; job `secrets` à chaque PR et push (nouveaux commits) ; analyse de tout l'historique chaque lundi et à la demande ; refus du push par GitHub | Check obligatoire, rapport SARIF archivé en artefact, refus du commit en local | La valeur révoquée reste dans l'historique (choix argumenté au TP 3A). gitleaks ne voit pas tout : il a manqué l'identifiant de la ligne 9. La révocation sous 24 h reste une action humaine. |
| **R2** – Revue par une personne distincte, approbation tracée | PR obligatoire, checks obligatoires, approbation des environnements `production` et `azure` | Ruleset `protection-main`, jobs de déploiement du CD | Historique des PR et des approbations dans Actions | **Non couverte** pour la revue par une autre personne : projet individuel, « Prevent self-review » désactivé. Dérogation en cours (R8). Proposition : un second relecteur, une approbation exigée dans le ruleset, « Prevent self-review » activé. |
| **R3** – Aucune vulnérabilité haute ou critique corrigeable en production | pip-audit (toute vulnérabilité connue) ; Trivy sur les fichiers et sur l'image (haute ou critique, avec correctif) | Jobs `sca` et `image` à chaque PR, push sur `main` et chaque lundi ; checks obligatoires | Journaux des jobs, captures du TP 3B (échec) et du TP 3C (succès) | Les checks bloquent les PR, pas le CD : au TP 3B, une image vulnérable est partie en production. Les failles sans correctif ne sont pas signalées. Une image déjà en production n'est réanalysée qu'à la construction suivante. |
| **R4** – Analyse à chaque modification, bloquante dès « moyenne » | Bandit, bloquant dès la sévérité moyenne ; Semgrep, en rapport | Jobs `bandit` et `sast` à chaque PR et push ; Bandit en check obligatoire | Journaux, alertes Code scanning, tests de non-régression | Semgrep ne bloque pas : une anomalie qu'il serait seul à voir passerait. Bandit ne lit que le Python, pas le JavaScript ni les gabarits HTML. |
| **R5** – Image minimale, non root, analysée avant publication | Trivy sur l'image ; image `slim`, utilisateur non root et correctifs Debian dans le Dockerfile | Job `image` ; Dockerfile | Journaux Trivy, Dockerfile | **Partielle.** L'analyse ne conditionne pas la publication par le CD. Le cache de build du CD peut réutiliser une couche `apt-get upgrade` plus ancienne que l'image analysée. L'image de base est fixée par tag, pas par digest. Proposition : analyser l'image dans le CD avant de la publier. |
| **R6** – SBOM pour chaque version livrée | SBOM CycloneDX produit par Trivy | Job `image` | Artefact `sbom-cyclonedx`, conservé 90 jours | **Partielle.** Le SBOM est lié à une exécution, pas à une version, et il est effacé après 90 jours. Proposition : le produire dans le CD au moment du tag et le joindre à la release. |
| **R7** – Moindre privilège, secrets dans un coffre | `permissions: {}` puis droits par job, `persist-credentials: false`, actions épinglées par SHA, connexion OIDC à Azure, secrets d'environnement | Tous les workflows ; environnements GitHub | Fichiers des workflows, droits du jeton affichés dans chaque journal | Rien n'empêche un futur workflow non durci : l'option « Require actions to be pinned » n'est pas activée. Les secrets sont dans GitHub, pas dans un coffre dédié comme Azure Key Vault. |
| **R8** – Dérogations justifiées, validées, 30 jours au plus | Expiration automatique des exceptions Trivy (`exp:`) | `.trivyignore`, lu par les jobs `sca` et `image` ; `.gitleaksignore` | Fichiers versionnés et revus en PR, dérogation R2 dans ce rapport | La validation par le RSSI n'est pas tracée par un outil. L'entrée de `.gitleaksignore` n'expire pas : le secret est révoqué, l'exception est définitive. |
| **R9** – Tests de sécurité dynamiques en recette | Aucun | – | – | **Non couverte.** Proposition : un job DAST (OWASP ZAP en mode baseline) contre la recette, dans le CD, bloquant avant l'approbation de la production (jour 4). |
| **R10** – Journaux et preuves conservés 90 jours | Rétention réglée à 90 jours | Réglage du dépôt ; artefacts (SBOM, rapports JUnit, SARIF gitleaks) | Réglage du dépôt (capture du TP 3A), artefacts | 90 jours est aussi le maximum proposé : au-delà, il faut exporter les preuves. Celles qui sont versionnées dans ce rapport restent. |

Les règles non couvertes ou partielles conduisent à trois actions prioritaires :
1. **Conditionner la publication à l'analyse (R3, R5, R6).** Lancer Trivy et produire le SBOM dans le job `image` du CD, avant `docker push`, et joindre le SBOM à chaque release.
2. **Ajouter le DAST (R9).** ZAP contre la recette, avant l'approbation de la production.
3. **Clore la dérogation R2.** Un second relecteur et « Prevent self-review » dès que le projet n'est plus individuel.

### Difficultés rencontrées (TP 3C)

- **Tester un réglage de serveur sans lancer le serveur.** Le test remplace `Flask.run` par une fonction qui enregistre ses paramètres, puis exécute `wsgi.py` comme un script.
- **Un correctif qui n'est pas dans l'image de base.** Debian avait corrigé `libzstd1`, mais l'image `python:3.12-slim` n'avait pas encore été reconstruite. Changer de version de Python n'aurait rien changé : il fallait appliquer les mises à jour de sécurité dans le Dockerfile.
- **Une alerte que je croyais réelle.** Je pensais gunicorn 22.0.0 concerné par CVE-2024-6827. L'avis de sécurité montre que la faille s'arrête à la version 21 : les outils avaient raison.
- **Tout corriger dans une seule PR.** Les trois checks étaient indépendants : il fallait les rendre verts ensemble, sinon la PR restait bloquée.

### Ce que je retiens (TP 3C)

- Écrire le test avant la correction prouve deux choses : la faille existait, et elle est corrigée. Sans l'échec initial, un test vert ne démontre rien.
- La correction d'une injection SQL tient en une ligne, la requête paramétrée. Elle corrige aussi une panne : une apostrophe suffisait à provoquer une erreur.
- Mettre à jour vers les versions corrigées coûte souvent moins cher qu'une exception. L'exception reste pour ce qui n'a pas de correctif, avec une date de fin appliquée par l'outil.
- Une matrice de conformité sert surtout à voir ce qui manque : ici, la publication sans analyse préalable et l'absence de tests dynamiques.

## Jour 4 – DAST, non-régression, performance du pipeline

## Au-delà du sujet – Déploiement réel sur Azure

Cette partie a été réalisée après le tag `rendu-jour2`, en dehors du sujet et de sa liste de bonus (PR #19 à #22). Elle complète le TP 2B sans le remplacer.

Dans le TP 2B, la recette et la production sont des conteneurs lancés sur le runner GitHub. Ils disparaissent à la fin du job : l'application n'est jamais visible dans un navigateur. J'ai voulu voir ce que devient la chaîne face à un vrai hébergeur. Il faut alors authentifier le pipeline auprès du cloud, limiter ses droits, décider qui peut joindre l'application et gérer le démarrage à froid.

| Question | Réponse |
|---|---|
| Où tourne l'application ? | Azure Container Apps, région France Central, abonnement Azure for Students |
| Qui peut y accéder ? | Uniquement mon adresse IP : toutes les autres sont refusées |
| Comment le pipeline se connecte-t-il à Azure ? | Par OIDC, sans mot de passe ni clé stockés dans GitHub |
| Qui autorise un déploiement ? | Moi, par l'approbation de l'environnement GitHub `azure` |
| Quelle version est en ligne ? | 1.3.0, avec une interface web pour gérer les tâches |

### Architecture

| Élément | Choix |
|---|---|
| Service | Azure Container Apps |
| Ressources | Groupe `rg-vincitasks`, environnement `cae-vincitasks`, application `vincitasks` |
| Image | Celle que publie le CD sur GHCR, désignée par son digest |
| Réplicas | 0 au minimum : l'application s'arrête quand personne ne l'utilise et redémarre à la première requête |
| Accès | HTTPS sur l'URL fournie par Azure, limité à mon adresse IP |

Container Apps exécute telle quelle l'image du CD, fournit l'URL et le certificat HTTPS, et filtre les accès par adresse IP sans composant supplémentaire. Une machine virtuelle aurait aussi fonctionné, mais elle demande d'administrer un système complet et reste allumée en permanence.

```mermaid
flowchart LR
    GHA["GitHub Actions<br/>azure.yml<br/>environnement azure"]
    ENTRA["Microsoft Entra ID<br/>identité id-github-vincitasks"]
    subgraph AZ["Azure : groupe rg-vincitasks"]
        ACA["Container Apps<br/>vincitasks"]
    end
    GHCR[("GHCR<br/>image versionnée")]
    MOI["Mon poste"]
    AUTRE["Autre réseau"]
    GHA -->|"1. jeton OIDC"| ENTRA
    ENTRA -->|"2. accès limité au groupe"| GHA
    GHA -->|"3. image par digest"| ACA
    ACA -->|"4. tire l'image"| GHCR
    GHA -->|"5. test de fumée"| ACA
    MOI -->|"HTTPS, IP autorisée"| ACA
    AUTRE -.-x|"refusé"| ACA
```

![Application vincitasks dans le portail Azure](docs/captures/bonus-azure-portail.png)

*① groupe de ressources dédié, application en cours d'exécution, région France Central, abonnement Azure for Students (identifiant d'abonnement masqué) · ② URL de l'application · ③ environnement `cae-vincitasks`, de type Express*

### Sécurité : accès réseau et identité du pipeline

> [!WARNING]
> VinciTasks contient des failles laissées exprès pour les jours 3 et 4 : une recherche construite par concaténation SQL (`GET /tasks/search`) et un `yaml.load` non sécurisé (`POST /tasks/import`) qui permet d'exécuter du code à distance. Ouverte sur Internet, l'application serait exploitable par n'importe qui.

**Accès réseau.** Une règle d'accès autorise uniquement mon adresse IP. Dès qu'une règle d'autorisation existe, Container Apps refuse toutes les autres adresses. Je l'ai vérifié depuis un autre réseau : en 4G, le téléphone reçoit « denied by IP access control », alors que mon poste obtient une réponse normale. Si je travaille depuis un autre réseau, mon adresse change et la règle `mon-poste` doit être mise à jour.

**Connexion sans mot de passe (OIDC).** À chaque exécution, GitHub remet au job un jeton signé, de courte durée, qui indique d'où il vient : le dépôt et l'environnement. Azure ne l'accepte que s'il correspond exactement à l'identité fédérée enregistrée sur l'identité managée `id-github-vincitasks` : dépôt `ERM-ops/vincitasks`, environnement `azure`. Un autre dépôt, ou un job hors de cet environnement, n'obtient aucun accès.

**Droits limités.** L'identité a le rôle Contributeur sur le seul groupe `rg-vincitasks` : même détourné, cet accès ne s'étend pas au reste de l'abonnement. Côté GitHub, les permissions sont retirées au niveau du workflow (`permissions: {}`), puis limitées pour le job à `contents: read`, `packages: read` et `id-token: write`. Ce dernier droit sert uniquement à demander le jeton OIDC.

| Valeurs stockées dans GitHub | Nature | Emplacement |
|---|---|---|
| `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | Identifiants, pas des mots de passe | Secrets de l'environnement `azure` : masqués dans les logs et lisibles seulement par un job de cet environnement |

### Workflow de déploiement `azure.yml`

Ajouté par la PR #19. Il se lance à la main depuis l'onglet Actions, avec la version à déployer en entrée.

1. Il vérifie que la version est au format `X.Y.Z`, comme le retour arrière. Aucun texte arbitraire ne peut donc atteindre une commande.
2. Il attend mon approbation : le job tourne dans l'environnement `azure`, qui exige un relecteur (ERM-ops) et n'accepte que la branche `main`.
3. Il retrouve le digest de `ghcr.io/erm-ops/vincitasks:<version>`, avec un échec explicite si cette version n'existe pas.
4. Il se connecte à Azure par OIDC, puis met à jour l'application avec l'image désignée par ce digest. Azure reçoit exactement l'image passée en recette et en production.
5. Il autorise temporairement l'adresse IP du runner. Sans cela, le test de fumée serait refusé comme n'importe quel visiteur.
6. Il interroge `/health` toutes les 5 s, 30 fois au plus, jusqu'à lire la version attendue. Cette marge couvre le démarrage à froid quand aucun réplica ne tournait.
7. Il écrit le résumé du déploiement, puis retire l'adresse du runner, même si une étape précédente a échoué (`if: always()`).

![Résumé du premier déploiement réussi sur Azure](docs/captures/bonus-azure-resume.png)

*① exécution n°1 relancée après correction, réussie en 1 min 38 s · ② version déployée : 1.1.0 · ③ image désignée par son digest · ④ URL de l'application, accès limité aux IP autorisées*

### De l'API à l'interface web : v1.2.0 puis v1.3.0

À la première ouverture de l'URL, l'application répondait « Not Found ». C'est normal pour cette API : elle n'avait pas de route `/`, seulement `/health` et `/tasks`. Deux versions ont suivi :

| Version | PR | Changement |
|---|---|---|
| 1.2.0 | #20 | `GET /` renvoie le nom de l'application, sa version et la liste de ses routes, en JSON. |
| 1.3.0 | #22 | `GET /` affiche une page web pour gérer les tâches : ajout, filtre par priorité, passage à « terminée ». Le JSON reste disponible sur `GET /api`. |

Choix faits pour ne rien casser :
- **Une adresse, deux réponses.** Un navigateur indique dans l'en-tête `Accept` qu'il préfère du HTML : il reçoit la page. Un client d'API (`curl`, script, test) reçoit le même JSON qu'en 1.2.0. Flask choisit avec `request.accept_mimetypes.best_match`, et le JSON est la réponse par défaut.
- **En-tête `Vary: Accept`.** Il signale aux caches que la réponse dépend de l'en-tête `Accept`. Un proxy ne servira donc pas la page HTML à un client qui attend du JSON.
- **Pas d'injection de code dans la page.** Le JavaScript insère les titres de tâches avec `textContent`, jamais avec `innerHTML`. Un titre comme `<script>alert(1)</script>` s'affiche tel quel et ne s'exécute pas : c'est la protection contre le XSS (injection de script dans une page).
- **Aucune dépendance ajoutée.** Flask sert déjà les gabarits HTML et les fichiers statiques ; le JavaScript n'utilise aucun framework.
- **Tests.** Quatre tests remplacent celui de la page d'accueil : JSON pour un client d'API (sans en-tête `Accept`, avec `*/*` et avec `application/json`), HTML et en-tête `Vary` pour un navigateur, fichiers statiques servis, route `/api`. Le projet compte maintenant 16 tests.

Les deux versions sont des incréments mineurs : chacune ajoute une fonctionnalité, et un client d'API existant obtient toujours les mêmes réponses.

### Parcours complet de la v1.3.0

La v1.3.0 a suivi toute la chaîne, du poste de travail jusqu'à Azure. Heures relevées dans GitHub Actions, le 02/12 :

| Heure | Étape | Durée |
|---|---|---|
| Avant le commit | Lint, 16 tests et vérification de l'interface en local | – |
| 10:54:57 | Ouverture de la PR #22 | – |
| 10:55:02 | CI : lint, puis tests Python 3.11 et 3.12 | 28 s |
| 10:55:45 | Fusion dans `main` par merge commit | – |
| 10:55:48 | CD sur `main` : image, recette, production après approbation | 1 min 27 s |
| 10:58:16 | CD du tag `v1.3.0` : image, recette, production après approbation, release | 3 min 36 s |
| 11:06:04 | Déploiement Azure n°5 : approbation, puis job | 2 min 11 s, dont 66 s de job |
| 11:08:15 | v1.3.0 en ligne sur Azure | – |

Il s'écoule 13 minutes entre l'ouverture de la PR et la mise en ligne sur Azure. Les jobs eux-mêmes totalisent moins de 5 minutes. Le reste correspond aux étapes humaines : trois approbations, la pose du tag, le lancement du déploiement Azure et les captures prises en chemin. Comme pour le retour arrière du jour 2, c'est là que se joue la durée.

**Avant le commit : vérification en local.**

![Lint et tests en local avant le commit](docs/captures/bonus-tests-locaux.png)

*① branche `feat/interface-web` · ② fichiers modifiés, pas encore commités · ③ ruff : aucune erreur · ④ 16 tests réussis*

![Interface web en local avant le commit](docs/captures/bonus-interface-locale.png)

*① serveur Flask local · ② version passée au lancement : 1.3.0-local · ③ trois priorités et une tâche terminée · ④ titre `<script>alert(1)</script>` affiché comme du texte, sans exécution*

**Release publiée par le pipeline.**

![Release v1.3.0](docs/captures/bonus-release-v1.3.0.png)

*① release `v1.3.0`, marquée comme la plus récente · ② publiée par github-actions sur le commit de fusion `21d6b9d` · ③ notes générées : PR #21 et #22*

**Déploiement sur Azure, après approbation.**

![Approbation du déploiement Azure de la v1.3.0](docs/captures/bonus-azure-approbation.png)

*① déploiement Azure n°5, lancé à la main sur `main` (commit `21d6b9d`) · ② environnement `azure` : relecture d'ERM-ops requise · ③ approbation avant tout accès à Azure*

**Résultat en ligne.**

![Interface web de la v1.3.0 sur Azure](docs/captures/bonus-interface-web.png)

*① URL de l'application sur Azure Container Apps · ② version 1.3.0, celle du tag · ③ tâches créées depuis l'interface*

### Un test de fumée plus lisible (PR #21)

Le test de fumée du CD réussissait, mais son log se terminait par une erreur : `curl: (56) Recv failure: Connection reset by peer`. Cette ligne venait de la première tentative, lancée pendant le démarrage du conteneur ; la tentative suivante réussissait sans rien afficher. À la lecture, on croyait à un échec. Le script affiche désormais chaque tentative et le résultat final.

![Avant : log du test de fumée de la PR #20](docs/captures/bonus-smoke-test-avant.png)

*Avant. ① étape réussie · ② seule trace affichée : une erreur `curl`, sans message de réussite*

![Après : log du test de fumée de la PR #21](docs/captures/bonus-smoke-test-lisible.png)

*Après. ① étape réussie · ② tentative 1 : l'application démarre encore ; tentative 2 : version vérifiée*

### Difficultés rencontrées

- **Nom de secret refusé.** J'avais saisi `$CLIENT_ID` comme nom. GitHub n'accepte que des lettres, des chiffres et `_`, sans chiffre en première position. Les trois secrets ont été nommés `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` et `AZURE_SUBSCRIPTION_ID`.
- **Connexion OIDC refusée (`AADSTS700213`).** Azure ne trouvait aucune identité fédérée correspondant au jeton présenté : une valeur provisoire était restée à la place du sujet exact. Le message d'erreur donne ce sujet. Pour ce dépôt, GitHub y inclut les identifiants numériques du compte et du dépôt (`repo:ERM-ops@251185879/vincitasks@1477725961:environment:azure`), et non la forme courte `repo:ERM-ops/vincitasks:environment:azure`. Après correction de l'identité fédérée, la même exécution, relancée, a réussi.
- **Pas de demande d'approbation.** Le premier déploiement réussi a démarré sans attendre ma validation : la case « Required reviewers » de l'environnement `azure` n'était pas cochée. C'est la même erreur qu'au jour 2. Depuis, je vérifie une protection en la déclenchant, et plus seulement en relisant sa configuration.
- **« Not Found » en local avec le nouveau code.** Un ancien conteneur `vincitasks:1.1.0` écoutait encore sur le port 8000 et répondait à la place du serveur Flask. `docker ps` l'a montré, et `docker rm -f` l'a supprimé.
- **Tag `v1.3.0` non annoté.** Les tags précédents ont été créés avec `git tag -a`, celui-ci avec `git tag`. Le pipeline et la release fonctionnent de la même façon ; le recréer aurait relancé le CD sur une release déjà publiée. Je garde `git tag -a` pour les prochaines versions.

![Échec de la connexion OIDC lors de la première exécution](docs/captures/bonus-azure-oidc-erreur.png)

*① première exécution en échec après 22 s · ② `AADSTS700213` : aucune identité fédérée ne correspond au sujet présenté par GitHub*

### Limites et suites possibles

| Limite | Conséquence | Suite possible |
|---|---|---|
| Base SQLite dans `/tmp`, à l'intérieur du conteneur | Données perdues à chaque redémarrage, nouvelle révision ou arrêt faute de trafic | Base managée, par exemple Azure Database for PostgreSQL |
| Adresse IP du runner autorisée pendant le test de fumée | Cette adresse appartient à GitHub et peut être attribuée à une autre machine après le job ; le `\|\| true` du retrait masquerait un échec | Vérifier en fin de job que la règle `runner-github` a disparu |
| Déploiement Azure séparé du CD | La production du TP et Azure peuvent servir des versions différentes | Appeler ce déploiement à la fin du CD, pour les tags de version |
| `docker/login-action@v3` sur Node.js 20 | Avertissement à chaque exécution, comme pour les actions du jour 1 | Passer à la version majeure suivante |

### Ce que je retiens

- Un hébergement réel pose des questions que la simulation du TP 2B évite : comment le pipeline s'authentifie, avec quels droits, et qui peut joindre l'application.
- Avec OIDC, il n'y a plus de mot de passe à stocker ni à renouveler. La sécurité dépend alors de la précision de l'identité fédérée : un sujet trop large ouvrirait l'accès à d'autres dépôts ou environnements.
- Une application qui contient des failles connues ne s'expose pas, même pour une démonstration. La restriction a été vérifiée depuis un autre réseau.
- La négociation de contenu a permis de changer ce que voit un navigateur sur `/` sans modifier la réponse de l'API.
- Sur la v1.3.0, moins de 5 des 13 minutes entre la PR et la mise en ligne sont du temps machine. Le contrôle humain sur chaque mise en production a un coût, et c'est sur lui qu'il faudrait agir pour livrer plus vite.
