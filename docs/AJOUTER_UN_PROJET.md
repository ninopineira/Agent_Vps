# Brancher un projet sur Hermes

Il y a deux cas, à ne pas confondre :

| Cas | Ce qu'il faut faire |
|---|---|
| **Coder** sur un projet (nouveau ou dépôt GitHub existant) | **Rien.** Demande-le à Hermes : il propose une tâche avec `nouveau=true` ou `depot_github="toi/projet"`. Le projet est enregistré à la première tâche confirmée. |
| Donner à Hermes l'accès à un **service qui tourne** (le bot de trading, un site avec une base…) pour le consulter ou lui proposer des actions | Un **serveur MCP** propre à ce service, décrit ci-dessous. |

## Brancher le bot de trading (déjà prêt)

Le dépôt trading fournit déjà son serveur MCP (`trading-mcp.service`, 127.0.0.1:9101, utilisateur `tgbot`).

1. Jeton : `05_hermes.sh` le recopie automatiquement depuis `/etc/trading/mcp.env` dans `~hermes/.hermes/.env` (`TRADING_MCP_TOKEN`). Vérifie avec `sudo grep -c '^TRADING_MCP_TOKEN=.' /home/hermes/.hermes/.env`, qui doit afficher `1`.
2. `sudo nano /etc/hermes/config.yaml` → décommente le bloc `trading:` sous `mcp_servers`.
3. `sudo systemctl enable --now trading-mcp && sudo systemctl restart hermes-gateway`
4. Dans le bot Hermes : « quel est le statut du trading ? ». Une proposition de consigne arrive ensuite dans le **bot trading**, et non dans le bot Contrôle.

> `mise_a_jour.sh` réinstalle `/etc/hermes/config.yaml` depuis le dépôt, ce qui remet le bloc trading en commentaire. Le script te prévient : décommente-le de nouveau après chaque mise à jour, ou décommente-le directement dans `hermes/config.yaml` du dépôt et commite.

## Un nouveau service

Modèle prêt à copier : `hermes/projets/_modele/` (`mcp_server_modele.py`, `projet-mcp.service`, `PROJET.md`).

1. Le service tourne sous **son propre utilisateur Linux** (jamais `hermes`, `agent` ni `codeur`).
2. Son serveur MCP écoute sur `127.0.0.1`, au port suivant du registre (`hermes/projets/REGISTRE.md` : 9103, 9104…), avec un jeton (`openssl rand -hex 32`) dans un fichier `600`.
3. Commence par des outils **en lecture**. Tout outil qui a un effet réel (envoyer un message, modifier des données, dépenser de l'argent) doit seulement **proposer**, avec une confirmation **hors d'Hermes**, sur le modèle du bot Contrôle ou du bot trading.
4. Rédige son `PROJET.md` : but, outils, ce qu'Hermes ne doit pas faire.
5. Ajoute le serveur dans `hermes/config.yaml` (`mcp_servers.<nom>`, avec `tools.include`), mets le jeton dans `~hermes/.hermes/.env`, ajoute une ligne à `REGISTRE.md`, puis déploie (`mise_a_jour.sh`) et redémarre `hermes-gateway`.
