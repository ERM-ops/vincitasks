## Jour 1 – Contrôle des changements et premier pipeline
# Rapport de TP – CI/CD M1

Nom(s) : Elyes ROUILLE
Dépôt : https://github.com/ERM-ops/vincitasks

- Règles de protection choisies et justification :

  Ruleset `protection-main`, actif sur la branche par défaut (`main`), liste de contournement vide.

  | Règle | Risque couvert |
  |---|---|
  | Require a pull request before merging | Aucun code n'arrive sur main sans PR visible et relue, ce qui évite le scénario des deux incidents : du code poussé directement, jamais testé. |
  | Restrict deletions | Empêche de supprimer main, par erreur ou par malveillance. |
  | Block force pushes | Empêche de réécrire l'historique de main et donc d'effacer des commits déjà intégrés. |
  | Dismiss stale approvals | Une approbation ne vaut que pour le code relu : un nouveau commit l'annule. |
  | Require conversation resolution | Impossible de fusionner en laissant une remarque de relecture sans réponse. |
  | Bypass list vide | Les règles s'appliquent aussi à l'administrateur, dont le compte est le plus dangereux s'il est compromis. |

  Travail en solo : 0 approbation obligatoire, car GitHub n'autorise pas l'auteur d'une PR à l'approuver. La relecture a été faite par un camarade, en commentaire sur la PR #2. « Require review from Code Owners » n'est pas activé pour la même raison : étant le seul code owner, je ne pourrais jamais satisfaire la règle.

- Preuve du refus de push direct (capture) :

  ![Refus du push direct sur main](docs/captures/j1-refus-push-direct.png)

- Durée du pipeline avant / après cache : (TP 1B et 1C)
- Difficultés rencontrées : Mon premier commit est parti sans le préfixe chore:. Je ne peux plus le corriger, puisque le ruleset interdit de réécrire main. Ça montre l'intérêt de vérifier avant de pousser.
Le commit de test de l'étape 4 restait en local après le refus. Il a fallu l'annuler avec git reset --hard origin/main.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
