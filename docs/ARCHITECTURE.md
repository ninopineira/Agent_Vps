# Architecture

## Les composants

| Composant | Utilisateur Linux | Écoute | Secrets qu'il détient | Rôle |
|---|---|---|---|---|
| Hermes (`hermes-gateway`) | `hermes` | — (Telegram en sortie) | token du bot Hermes, jetons du proxy et du MCP | conversation, clarification, propositions |
| Proxy de budget (`agent-budget`) | `agent-api` | 127.0.0.1:9200 | **clé API Claude** | API tant que le plafond mensuel n'est pas atteint, puis Ollama |
| Serveur MCP code (`agent-mcp`) | `agent` | 127.0.0.1:9102 | jeton MCP | outils d'Hermes : lister, **proposer**, suivre, budget |
| Bot Contrôle (`agent-controle`) | `agent` | — (Telegram en sortie) | token du bot Contrôle, jeton admin du proxy | **confirmation humaine**, résultats, `/budget`, `/local` |
| Exécuteur (`agent-executeur`) | `agent` (+ `codeur` via sudo) | — | **jeton GitHub** | prépare, lance Claude Code, publie la branche, ouvre la PR |
| Claude Code | `codeur` | — | **jeton d'abonnement** (`claude setup-token`) | écrit le code, lance les tests, commite |
| Ollama | `ollama` | 127.0.0.1:11434 | — | modèle local `agent-local` (secours) |

Trois bots Telegram distincts : **Hermes** (conversation), **Contrôle** (confirmations) et, si tu l'utilises, le **bot trading**. Le bot Contrôle fonctionne même si Hermes est arrêté.

## Cycle de vie d'une tâche

```
Hermes ── proposer_tache ──▶ proposee ──(30 min sans réponse)──▶ expiree
                               │  ├── ❌ Refuser ──▶ refusee
                               │  └── ✅ Lancer (bot Contrôle, ton identifiant, nonce)
                               ▼
                           confirmee ──(/annuler)──▶ annulee
                               │ exécuteur (une tâche à la fois, ≤ 10 par jour)
                               ▼
                           en_cours ──(/annuler)──▶ annulation_demandee ──▶ annulee
                               │
                               ├──▶ reussie  (branche + PR, ou « aucune modification »)
                               └──▶ echouee  (erreur, durée max ; le travail partiel est publié)
```

### Ce que fait l'exécuteur pour une tâche confirmée

1. **Projet** : déjà connu, sinon il l'enregistre. Pour `depot_github`, il lit la branche par défaut sur GitHub. Pour `nouveau`, il crée un dépôt **privé** si `github.creer_depots` le permet, sinon le projet reste local.
2. **Miroir** : il met à jour `/srv/agent/miroirs/<projet>.git` depuis GitHub, avec le jeton passé par variables `GIT_CONFIG_*`, jamais dans les arguments.
3. **Préparation** (`codeur`) : il clone ou met à jour la copie de travail depuis le miroir, puis crée la branche `hermes/<n°>-<titre>` depuis la base.
4. **Claude Code** (`codeur`) : `claude -p <consigne> --output-format json --max-turns N --permission-mode dontAsk --permission-prompts none --strict-mcp-config --allowedTools … --disallowedTools …`. L'exécuteur surveille l'annulation et la durée maximale (SIGTERM relayé par sudo).
5. **Finalisation** (`codeur`) : il commite ce qui reste.
6. **Lecture** (`agent`) : `git fetch` depuis la copie de travail vers le miroir. C'est une lecture seule, qui n'exécute aucun hook du dépôt de `codeur`.
7. **Publication** (`agent`) : push de la branche (et de `main` pour un projet neuf), puis ouverture de la PR par l'API GitHub.
8. **Mise en ligne** (`agent`, pour un projet de la section `publication`, ou pour tout projet dont la branche contient le dossier de `publication_auto`, publié dans `racine/<projet>`) : `git archive` du dossier `source` de la branche, lu dans le miroir. Les fichiers ordinaires commités remplacent le contenu de `cible`, en 644. Les liens symboliques sont ignorés. Un échec n'annule pas la tâche : il est signalé dans le résumé.
8 bis. **Vidéo** (projet de la section `video`, skill `video-2d-histoire`) : si Claude Code a écrit `rendus/<n°>/rendu.json` (nombre de parties), `agent-codeur rendre <n°>` fait le rendu final et le montage de chaque partie **sans Claude** (priorité basse, durée `duree_max_rendu_min`, annulable), puis les vidéos sont copiées dans `/srv/agent/videos` (`<n°>-<partie>.mp4`) ; le bot Contrôle les envoie dans l'ordre après le résultat et les supprime. Un échec du rendu met la tâche en échec (la PR de l'histoire reste ouverte).
9. **Résultat** : statut, branche, PR, diffstat, résumé de Claude Code. Le bot Contrôle te l'envoie.

## Le budget

- Le proxy lit l'`usage` de chaque réponse de l'API (y compris en flux SSE : `message_start`, `message_delta`) et le convertit en dollars avec `budget.tarifs`. Il compte les écritures et lectures de cache, et applique le tarif « long » au-delà de 100 000 tokens de prompt.
- Euros = dollars × `eur_par_usd` (0,95, prudent). Le mois est le mois calendaire UTC, comme la facturation.
- Le mode **local** s'applique dans trois cas : dépense ≥ plafond, crédit refusé par Anthropic (jusqu'à la fin du mois), ou `/local on`. Le proxy adapte alors la requête pour Ollama : il retire la réflexion, le cache, `tool_choice` et les outils serveur, et remplace le modèle par `agent-local`.
- En cas d'erreur transitoire d'Anthropic (429, 5xx, 529), la requête concernée bascule sur le modèle local (`repli_sur_erreur`).
- **Deuxième plafond, côté Anthropic** : crédit prépayé sans rechargement automatique dans la Console. Même si le proxy avait un bug, tu ne dépenserais pas plus que ce crédit.
- Hermes ne peut pas changer de mode : `/mode` exige le jeton admin, que seul le bot Contrôle connaît.

## Sécurité : qui peut quoi

| Menace | Barrière |
|---|---|
| Un texte piégé (news, page web, dépôt) pousse Hermes à agir | Hermes n'a pas de terminal ; il ne peut que proposer, et toute proposition attend ton clic (avec nonce, sur ton identifiant Telegram) |
| Hermes s'ajoute des outils ou change de modèle | configuration épinglée par root (`/etc/hermes/config.yaml`) ; liste fermée `tools.include` |
| Hermes vide le budget | proxy plafonné ; liste de modèles autorisés ; crédit prépayé sans rechargement |
| Claude Code, détourné, publie ou supprime sur GitHub | il n'a pas le jeton : la publication est faite par `agent` après coup ; `git push` est interdit dans ses outils |
| Claude Code lit des secrets ou le trading | utilisateur `codeur` sans groupe ; `InaccessiblePaths` systemd ; réglages verrouillés `/etc/claude-code/managed-settings.json` (`Read(//etc/**)`… refusés) |
| `agent` est détourné via sudo | la règle sudoers n'autorise QUE `agent-codeur`, qui valide chaque argument (regex, chemins, nombres) |
| Facturation API de Claude Code par erreur | `agent-codeur` retire `ANTHROPIC_API_KEY` et compagnie avant de lancer `claude` ; seul `CLAUDE_CODE_OAUTH_TOKEN` est fourni |

**Limite assumée** : Claude Code peut exécuter du code (tests, `npm`, Python), qui peut lui-même accéder au réseau. C'est nécessaire pour développer. La barrière est l'utilisateur `codeur` : il n'a rien d'autre que les projets et son jeton d'abonnement.

## Fichiers sur le serveur

| Emplacement | Contenu | Droits |
|---|---|---|
| `/opt/agent-vps/` | code + `.venv` | root, lecture seule |
| `/etc/agent-vps/config.yaml` | configuration (sans secret) | root 644 |
| `/etc/agent-vps/budget.env` | clé API Claude, jetons du proxy | root 600 (lu par systemd) |
| `/etc/agent-vps/agent.env` | bot Contrôle, jeton GitHub, jeton MCP | root 600 (lu par systemd) |
| `/etc/agent-vps/claude.env` | jeton d'abonnement | root:codeur 640 |
| `/etc/agent-vps/codeur.conf` | outils autorisés, identité git | root 644 |
| `/srv/agent/agent.db` | tâches, projets, audit | agent |
| `/srv/agent/miroirs/` | dépôts nus | agent:codeur 2750 |
| `/srv/agent-api/budget.db` | dépenses | agent-api |
| `/home/codeur/projets/` | copies de travail de Claude Code | codeur:agent 2750 |
| `/home/codeur/.claude/skills/` | skills de Claude Code (`06_skills.sh`) | codeur 700 |
| `/home/codeur/rendus/<n°>/` | vidéos : `partie-<k>/` (histoire.js, voix, images, video.mp4), commun.js, rendu.json (`08_video.sh`) | codeur:agent 2750 |
| `/srv/agent/videos/` | vidéos en attente d'envoi par le bot Contrôle | agent 750 |
| `/etc/agent-vps/video.conf`, `/opt/agent-vps-video` | rendu vidéo : réglages, Python avec Playwright et Chromium sans écran | root, lecture seule |
| `/etc/agent-vps/azure-voix.env` | clé Azure Speech (voix des vidéos), lue par Claude Code | root:codeur 640 |
| `/usr/local/share/agent-vps/plugins/` | plugins de Claude Code, seule marketplace autorisée | root 755 |
| `/home/hermes/.hermes/` | mémoire, skills, `.env` d'Hermes | hermes 700 |
| `/etc/hermes/config.yaml` | configuration épinglée | root 644 |
| `/var/backups/agent-vps/` | sauvegardes (mises à jour) | root 700 |
