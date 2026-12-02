# Agent_Vps — ton VPS qui code pendant que ton PC est éteint

Tu parles à **Hermes** sur Telegram (« fais-moi un site pour le club », « ajoute une page contact au projet X »). Hermes clarifie, rédige une consigne précise et te la **propose**. Tu appuies sur **Lancer** dans le bot **Contrôle**, puis **Claude Code** travaille sur le VPS avec ton abonnement Claude. Il ouvre ensuite une **pull request** GitHub que tu relis depuis ton téléphone.

```
 Toi ─ Telegram ─▶ Hermes (bot 1) ──── conversation : API Claude Haiku, plafond 5 €/mois ────┐
                      │                                                                        │
                      │ MCP « code » (127.0.0.1:9102) : proposer_tache                proxy de budget
                      ▼                                                                 (127.0.0.1:9200)
                 tâche « proposée » ──▶ Bot Contrôle (bot 2) : [✅ Lancer] [❌ Refuser]     au-delà : Ollama
                                              │ ton clic                                    (modèle local)
                                              ▼
                 exécuteur (agent) ──sudo──▶ Claude Code (codeur, abonnement) sur une branche hermes/…
                      │ push + pull request (jeton GitHub, jamais vu par Claude Code)
                      ▼
                 GitHub privé ──▶ tu relis, fusionnes (+ mise en ligne auto si configurée)
```

## Ce qu'il faut savoir en 30 secondes

- **Coût API** : seule la conversation d'Hermes passe par l'API (Haiku 5.5, ≈ 0,10 $ / 0,50 $ par million de tokens). Elle est plafonnée à **5 € par mois**. Au-delà, un modèle local (Ollama) prend le relais. Le travail de code utilise **ton abonnement** Claude, sans surcoût.
- **Rien ne se lance sans toi** : Hermes ne fait que proposer. Seul ton clic dans le bot Contrôle lance une tâche.
- **Fusion par toi** : Claude Code travaille sur une branche, et tu fusionnes la PR. Exception : un projet listé dans `publication` (config.yaml) est mis en ligne automatiquement depuis la branche, à la fin de chaque tâche, sans relecture.
- **Isolation** : Hermes n'a pas de terminal. Claude Code n'a ni le jeton GitHub, ni accès au bot de trading. Chaque rôle a son utilisateur Linux.

## Organisation

| Dossier | Contenu |
|---|---|
| `agent_vps/budget/` | proxy de budget (API Claude ↔ Ollama), compteur mensuel |
| `agent_vps/taches/` | serveur MCP pour Hermes, file des tâches, exécuteur, miroirs git, API GitHub |
| `agent_vps/controle/` | bot Telegram « Contrôle » (confirmations, résultats, `/budget`) |
| `hermes/` | configuration ÉPINGLÉE d'Hermes, `SOUL.md`, fiches `PROJET.md` |
| `claude/` | lanceur `agent-codeur`, outils autorisés, règle sudoers, réglages verrouillés de Claude Code |
| `systemd/` | services durcis |
| `scripts/` | installation `01` → `05`, `mise_a_jour.sh`, `verifier.sh` |
| `pc/` | `deploiement.ps1` (archive du dernier commit → VPS) |
| `config/` | `config.example.yaml`, exemples de fichiers de secrets |
| `docs/` | architecture, installation, utilisation, ajout d'un projet, décisions |

## Démarrer

1. Lire [docs/INSTALLATION.md](docs/INSTALLATION.md) : comptes à préparer (deux bots Telegram, clé API, jeton GitHub, jeton d'abonnement), puis scripts `01` à `05`.
2. Au quotidien : [docs/UTILISATION.md](docs/UTILISATION.md).
3. Brancher le bot de trading ou un autre projet sur Hermes : [docs/AJOUTER_UN_PROJET.md](docs/AJOUTER_UN_PROJET.md).

Développement sur le PC : `uv sync`, puis `uv run pytest` et `uv run ruff check .`.
