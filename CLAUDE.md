# CLAUDE.md — Agent_Vps

Agent généraliste du VPS : Hermes (conversation Telegram, API plafonnée) propose des tâches de code ; l'utilisateur les confirme dans le bot « Contrôle » ; Claude Code les exécute sous l'utilisateur `codeur` avec l'abonnement ; l'exécuteur publie une branche et une pull request. Détails : `docs/ARCHITECTURE.md`.

## Règles non négociables

1. **Hermes propose, l'humain décide.** Aucun outil MCP ne confirme, ne lance, n'annule ni ne publie. Seul le bot Contrôle (identifiant Telegram autorisé, nonce par tâche) fait passer une tâche de `proposee` à `confirmee`. Un test vérifie la liste exacte des outils exposés.
2. **Hermes n'a pas de terminal** et n'accède aux projets que par des serveurs MCP (127.0.0.1, jeton, liste fermée), déclarés dans la configuration épinglée `/etc/hermes/config.yaml` (root).
3. **Le budget API est plafonné par le proxy** (`budget.plafond_eur` par mois, UTC). Hermes ne connaît jamais la vraie clé API, et seuls les modèles listés dans `budget.tarifs` passent par l'API.
4. **Claude Code n'a aucun secret d'un autre rôle.** Il tourne sous `codeur`, avec son seul jeton d'abonnement. Le jeton GitHub reste chez `agent`, qui échange le code par des miroirs nus et ne lance jamais git *dans* la copie de travail de `codeur`. `agent` ne peut lancer que `/usr/local/lib/agent-vps/agent-codeur` en tant que `codeur`.
5. **Jamais de `--bare`, `--dangerously-skip-permissions` ni de `Bash` non restreint** pour Claude Code. Il tourne en `--permission-mode dontAsk`, avec la liste d'outils de `/etc/agent-vps/codeur.conf`. Aucune clé API dans son environnement : elle serait facturée avant l'abonnement.
6. **Rien n'est fusionné ni mis en ligne automatiquement.** Les PR attendent l'utilisateur.
7. **Aucun secret dans le dépôt** : seulement des `*.example` avec des valeurs vides (un test le vérifie).

## Conventions

- Python ≥ 3.12, typage, `ruff` (lint + format), `pytest`. Docstrings et messages en français.
- Toute fonction réseau est derrière une interface remplaçable (proxy : `httpx.AsyncClient` injecté ; GitHub : `ServiceGitHub` ; lanceur : `Lanceur`). Aucun test ne fait d'appel réseau réel.
- Temps en UTC (`datetime` aware) ; heure de Paris seulement à l'affichage Telegram.
- Paramètres numériques dans `config.yaml`, jamais en dur.
- Scripts shell : `set -euo pipefail`, commentés, idempotents, confirmation avant modification, `cd /` au départ (via `_commun.sh`), sous-scripts lancés avec `bash`. `shellcheck` sans remarque.
- Avant d'utiliser une API externe (Hermes, Claude Code CLI, Ollama, GitHub, Telegram), vérifier sa documentation actuelle et consigner les écarts dans `docs/DECISIONS.md`.

## Façon de travailler

- Tests et linter verts avant chaque commit (`uv run pytest`, `uv run ruff check .`).
- Ne jamais se connecter au VPS ni exécuter `scripts/` depuis le PC : le déploiement passe par `pc/deploiement.ps1`, qui affiche les commandes à lancer.
- Demander avant toute action irréversible ou hors du dossier du projet.
