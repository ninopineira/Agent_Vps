#!/usr/bin/env bash
# 05 — Hermes, assistant général du VPS : utilisateur dédié sans droits, installation officielle,
# configuration ÉPINGLÉE par root (modèle via le proxy de budget, MCP en liste fermée), passerelle
# Telegram. Remplace vps/scripts/06_install_hermes.sh du dépôt trading (ne pas lancer les deux).
# Usage : sudo bash 05_hermes.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
SRC="$ICI/../hermes"
HOME_H="/home/hermes"
CONF_H="$HOME_H/.hermes"
[[ -f "$SRC/config.yaml" ]] || erreur "dossier hermes/ introuvable à côté des scripts."
[[ -f "$ETC_DIR/budget.env" ]] || erreur "lance d'abord 04_application.sh (jetons du proxy)."

titre "Ce script va :"
cat <<'EOF'
  1. créer l'utilisateur hermes : sans sudo, sans aucun groupe de projet ;
  2. installer Hermes avec le script officiel, SOUS l'utilisateur hermes, puis ffmpeg et l'extra
     « voice » (transcription locale des vocaux) ;
  3. épingler la configuration dans /etc/hermes/config.yaml (root : Hermes ne peut pas la modifier),
     copier SOUL.md et les fiches PROJET.md, créer ~hermes/.hermes/.env (600) avec les jetons internes ;
  4. installer et activer hermes-gateway.service (passerelle Telegram, durcie).
EOF
confirmer "Continuer ?" || exit 1

titre "1. Utilisateur hermes"
if id hermes >/dev/null 2>&1; then
  echo "Utilisateur hermes : déjà présent."
else
  useradd --create-home --home-dir "$HOME_H" --shell /bin/bash hermes   # shell requis par l'installateur
  passwd -l hermes >/dev/null
fi
for g in sudo adm agent codeur agent-api tradingro tradingctl; do
  if id -nG hermes | tr ' ' '\n' | grep -qx "$g"; then gpasswd -d hermes "$g"; fi
done
chmod 750 "$HOME_H"

titre "2. Installation d'Hermes (script officiel, utilisateur hermes)"
if sudo -u hermes -i bash -lc 'command -v hermes' >/dev/null 2>&1; then
  echo "Hermes déjà installé."
else
  curl -fsSL https://hermes-agent.nousresearch.com/install.sh -o /tmp/hermes-install.sh
  chmod 644 /tmp/hermes-install.sh
  echo "Script téléchargé dans /tmp/hermes-install.sh (tu peux le lire avant)."
  confirmer "Exécuter l'installation d'Hermes sous l'utilisateur hermes ?" || exit 1
  sudo -u hermes -i bash /tmp/hermes-install.sh
fi
HERMES_BIN="$(sudo -u hermes -i bash -lc 'command -v hermes')"
[[ -x "$HERMES_BIN" ]] || erreur "binaire hermes introuvable après installation."
echo "Binaire : $HERMES_BIN"
installer_voix_hermes

titre "3. Configuration"
install -d -o root -g root -m 755 /etc/hermes
install -o root -g root -m 644 "$SRC/config.yaml" /etc/hermes/config.yaml
install -d -o hermes -g hermes -m 700 "$CONF_H" "$CONF_H/projets"
install -o hermes -g hermes -m 644 "$SRC/SOUL.md" "$CONF_H/SOUL.md"
cp -r "$SRC/projets/." "$CONF_H/projets/"
chown -R hermes:hermes "$CONF_H/projets"
[[ -f "$CONF_H/.env" ]] || install -o hermes -g hermes -m 600 "$SRC/env.example" "$CONF_H/.env"
chmod 600 "$CONF_H/.env"
definir_si_vide "$CONF_H/.env" AGENT_PROXY_TOKEN "$(lire_valeur "$ETC_DIR/budget.env" AGENT_PROXY_TOKEN)"
definir_si_vide "$CONF_H/.env" CODE_MCP_TOKEN "$(lire_valeur "$ETC_DIR/agent.env" CODE_MCP_TOKEN)"
if [[ -f /etc/trading/mcp.env ]]; then
  definir_si_vide "$CONF_H/.env" TRADING_MCP_TOKEN "$(lire_valeur /etc/trading/mcp.env TRADING_MCP_TOKEN)"
  attention "Bot de trading détecté : décommente le bloc « trading » de /etc/hermes/config.yaml pour le brancher."
fi

titre "4. Service hermes-gateway"
sed "s|@HERMES_BIN@|$HERMES_BIN|" "$SRC/../systemd/hermes-gateway.service" > /etc/systemd/system/hermes-gateway.service
chmod 644 /etc/systemd/system/hermes-gateway.service
systemctl daemon-reload
systemctl enable hermes-gateway.service
attention "La passerelle n'est PAS démarrée : remplis d'abord $CONF_H/.env."

titre "Étapes manuelles"
cat <<EOF
  1. sudo -u hermes nano $CONF_H/.env   (TELEGRAM_BOT_TOKEN du bot HERMES, TELEGRAM_ALLOWED_USERS)
  2. Outils : sudo -u hermes -i hermes tools
     → DÉCOCHE terminal, file, code_execution, browser ; garde messaging, memory, skills (web si voulu)
  3. Vérifie : sudo -u hermes -i hermes config check   (les clés de /etc/hermes doivent apparaître)
  4. Démarre : sudo systemctl start hermes-gateway && journalctl -u hermes-gateway -f
  5. Telegram (bot Hermes) : « quel est mon budget API ? » puis « crée un projet test-agent avec un README
     qui dit bonjour » → la proposition doit arriver dans le BOT CONTRÔLE avec Lancer / Refuser.
EOF
