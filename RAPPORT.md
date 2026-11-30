# Rapport de TP – CI/CD M1

Nom(s) : Elyes ROUILLE
Dépôt : https://github.com/ERM-ops/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Ruleset `protection-main`, statut Active, appliqué à la branche par défaut (`main`), liste de contournement vide.

| Règle | Risque couvert |
|---|---|
| Require a pull request before merging | Aucun code n'arrive sur main sans PR visible et relue, ce qui évite le scénario des deux incidents : du code poussé directement, jamais testé. |
| Restrict deletions | Empêche de supprimer main, par erreur ou par malveillance. |
| Block force pushes | Empêche de réécrire l'historique de main et donc d'effacer des commits déjà intégrés. |
| Dismiss stale pull request approvals | Une approbation ne vaut que pour le code relu : un nouveau commit l'annule. |
| Require conversation resolution before merging | Impossible de fusionner en laissant une remarque de relecture sans réponse. |
| Liste de contournement vide | Les règles s'appliquent aussi à l'administrateur, dont le compte est le plus dangereux s'il est compromis. |

Choix liés au travail en solo :
- 0 approbation obligatoire : GitHub n'autorise pas l'auteur d'une PR à l'approuver. Avec 1 approbation obligatoire, aucune PR ne pourrait être fusionnée.
- « Require review from Code Owners » non activé, pour la même raison : je suis le seul code owner déclaré dans `.github/CODEOWNERS`.
- Limite assumée : sans second relecteur, l'outil ne garantit pas le principe des « quatre yeux ». En équipe, je passerais à 1 approbation obligatoire et j'activerais la revue par les code owners.

![Ruleset protection-main : actif, liste de contournement vide, cible main](docs/captures/j1-rules.png)

### Preuve du refus de push direct

Un commit poussé directement sur `main` est refusé par GitHub (`GH013: Repository rule violations`, « Changes must be made through a pull request »). Le commit local a ensuite été annulé avec `git reset --hard origin/main`.

![Refus du push direct sur main](docs/captures/j1-refus-push-direct.png)

### Contributions par Pull Request

- PR #1 (`chore/regles-contribution`) : ajout de `.github/CODEOWNERS` et du modèle de PR `.github/pull_request_template.md`.
- PR #2 (`feat/priorite-taches`) : ajout du champ `priorite` (basse, normale, haute ; normale par défaut ; réponse 400 si la valeur est invalide). Deux commits au format Conventional Commits, `feat:` puis `test:`. Trois tests ajoutés, soit 9 tests au total. Modèle de PR rempli. Fusion en merge commit pour garder les deux commits visibles dans l'historique.

![Tests, commits et push de la branche feat/priorite-taches](docs/captures/j1-pr-priorite-2.png)

![PR #2 : modèle rempli, commits, commentaire et fusion](docs/captures/j1-pr-priorite.png)

Relecture : sans binôme, j'ai laissé un commentaire de validation sur la PR #2 depuis mon propre compte. Ce n'est pas une relecture indépendante : c'est la limite du travail en solo décrite plus haut.

### Durée du pipeline avant / après cache

À compléter aux TP 1B et 1C.

### Difficultés rencontrées

- Le premier commit a été poussé sans le préfixe `chore:`. Il n'est plus corrigeable, puisque le ruleset interdit de réécrire l'historique de `main`. Cela montre l'intérêt de vérifier un commit avant de le pousser.
- Après le refus du push direct, le commit de test restait en local : ma branche avait un commit d'avance sur `origin/main`. Il a fallu l'annuler avec `git reset --hard origin/main`.
- La première version de ce rapport contenait un en-tête dupliqué. Je l'ai corrigée par de nouvelles PR : `main` étant protégée, même une correction de documentation passe par une PR.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline