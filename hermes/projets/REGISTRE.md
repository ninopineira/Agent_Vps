# Registre des projets accessibles à Hermes (tenu à la main)

| Projet | Port MCP | Utilisateur Linux | Unité systemd | Jeton (~hermes/.hermes/.env) | Effet réel |
|---|---|---|---|---|---|
| code | 9102 | agent | agent-mcp.service | CODE_MCP_TOKEN | propositions de tâches, confirmées dans le bot Contrôle |
| trading (facultatif) | 9101 | tgbot | trading-mcp.service | TRADING_MCP_TOKEN | propositions de consignes, confirmées dans le bot trading |
| _(suivant)_ | 9103 | … | … | … | … |

Ports réservés : 9200 (proxy de budget), 11434 (Ollama), 8080 (tableau de bord trading).

Procédure d'ajout : `docs/AJOUTER_UN_PROJET.md`.
