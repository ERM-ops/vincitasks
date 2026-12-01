# Rapport de TP – CI/CD M1

Nom(s) : Elyes ROUILLE
Dépôt : https://github.com/ERM-ops/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Note sur le rendu

- Le 30/11 à 16h33, le tag `rendu-jour1` a été posé sur `main`. À ce moment, la PR #9 (cache) et la PR #10 (ce rapport, parties TP 1B et 1C) étaient ouvertes mais pas encore fusionnées. Ce tag ne contient donc que la partie TP 1A du rapport.
- Les étapes 12 et 13 du TP 1C, la fusion de la PR #9 et celle de ce rapport ont été réalisées le 01/12. Le tag `rendu-jour1-complet` marque l'état final.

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

![Passage 1 : cache absent au démarrage](docs/captures/j1c-cache-passage1-notfound.png)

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
- Vérification : deux pushs rapprochés sur la branche de la PR #9. L'exécution du premier a été annulée.
- Badge de statut en haut du README. Il affiche le résultat de la dernière exécution du workflow sur la branche par défaut.

![Exécution annulée par un push plus récent](docs/captures/j1c-concurrency-annule.png)

Limite : avec ce groupe, l'annulation s'applique aussi à `main`. Si deux fusions se suivent de près, l'exécution de la première est annulée, et un commit de `main` peut ne jamais être entièrement validé. Amélioration possible : n'annuler que sur les PR, avec `cancel-in-progress: ${{ github.event_name == 'pull_request' }}`.

### TP 1C – Checks obligatoires et preuve du blocage

Dans le ruleset `protection-main` :
- **Require status checks to pass**, avec les checks `Lint (ruff)`, `Tests (Python 3.11)` et `Tests (Python 3.12)` ;
- **Require branches to be up to date before merging**.

Le lint est rendu obligatoire au même titre que les tests. Si le lint échoue, les jobs de tests sont « sautés », et GitHub compte un job sauté comme réussi pour un check obligatoire : sans le lint dans la liste, une PR qui casse le style ne serait pas bloquée.

Preuve, PR #11 : un commit casse volontairement `test_health`. `Lint (ruff)` passe, `Tests (Python 3.11)` et `Tests (Python 3.12)` échouent, et la fusion est bloquée. La PR a ensuite été fermée sans fusion.

![Checks obligatoires dans le ruleset](docs/captures/j1c-ruleset-checks.png)

![Fusion bloquée sur une PR en échec](docs/captures/j1c-merge-bloque.png)

### Difficultés rencontrées

- Le premier commit a été poussé sans le préfixe `chore:`. Il n'est plus corrigeable, puisque le ruleset interdit de réécrire l'historique de `main`. Cela montre l'intérêt de vérifier un commit avant de le pousser.
- Après le refus du push direct, le commit de test restait en local : ma branche avait un commit d'avance sur `origin/main`. Il a fallu l'annuler avec `git reset --hard origin/main`.
- La première version de ce rapport contenait un en-tête dupliqué. Je l'ai corrigée par de nouvelles PR : `main` étant protégée, même une correction de documentation passe par une PR.
- La PR #7, prévue pour être fermée sans fusion, a été fusionnée. Ce n'est pas bloquant, car le revert annule la casse, mais l'historique de `main` contient ces deux commits.
- La PR #8 a été fusionnée avant l'ajout du cache. Son titre et sa description ont été corrigés ensuite, mais le message du commit de fusion garde le titre initial, qui mentionnait le cache et la concurrence.
- Le cache n'a pas réduit la durée du pipeline. Il a fallu comprendre ce qu'il contient réellement pour interpréter les mesures.
- Le 30/11, le tag de rendu a été posé avant la fusion des PR #9 et #10, et trois captures du rapport étaient mal nommées. Corrigé le 01/12.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline