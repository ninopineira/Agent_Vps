#!/usr/bin/env bash
# 04 — Application : code dans /opt/agent-vps, environnement Python, configuration, secrets (jetons
# générés), services systemd. Idempotent. Lancé depuis l'archive décompressée (voir pc/deploiement.ps1).
# Usage : sudo bash /tmp/agent-vps-maj/scripts/04_application.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
SOURCE="$(cd "$ICI/.." && pwd)"
[[ -f "$SOURCE/uv.lock" && -d "$SOURCE/agent_vps" ]] || erreur "$SOURCE ne contient pas l'application."
id agent >/dev/null 2>&1 || erreur "lance d'abord 01_systeme.sh."

titre "Ce script va :"
cat <<EOF
  1. copier le code de $SOURCE dans $APP_DIR (root, lecture seule pour les services) ;
  2. créer l'environnement Python (uv sync, Python 3.12) ;
  3. installer $ETC_DIR/config.yaml et les fichiers de secrets s'ils n'existent pas (600),
     et générer les jetons internes (proxy, MCP) sans les afficher ;
  4. installer et ACTIVER les services agent-budget, agent-mcp, agent-controle, agent-executeur
     (ils ne démarrent qu'une fois les secrets remplis).
EOF
confirmer "Continuer ?" || exit 1

titre "1. Code"
rsync -a --delete --chown=root:root --chmod=D755,F644 --exclude '.venv/' --exclude '.git/' "$SOURCE/" "$APP_DIR/"

titre "2. Environnement Python"
cd "$APP_DIR"
"$UV_BIN" sync --frozen --no-dev --python 3.12
chmod -R a+rX "$APP_DIR/.venv"
cd /

titre "3. Configuration et secrets"
if [[ -f "$ETC_DIR/config.yaml" ]]; then
  echo "$ETC_DIR/config.yaml existe déjà : conservé."
else
  install -o root -g root -m 644 "$APP_DIR/config/config.example.yaml" "$ETC_DIR/config.yaml"
fi
for f in budget agent; do
  [[ -f "$ETC_DIR/$f.env" ]] || install -o root -g root -m 600 "$APP_DIR/config/$f.env.example" "$ETC_DIR/$f.env"
  chmod 600 "$ETC_DIR/$f.env"
done
definir_si_vide "$ETC_DIR/budget.env" AGENT_PROXY_TOKEN "$(jeton)"
definir_si_vide "$ETC_DIR/budget.env" AGENT_PROXY_ADMIN_TOKEN "$(jeton)"
definir_si_vide "$ETC_DIR/agent.env" AGENT_PROXY_ADMIN_TOKEN "$(lire_valeur "$ETC_DIR/budget.env" AGENT_PROXY_ADMIN_TOKEN)"
definir_si_vide "$ETC_DIR/agent.env" CODE_MCP_TOKEN "$(jeton)"

titre "4. Services"
for u in agent-budget agent-mcp agent-controle agent-executeur; do
  install -o root -g root -m 644 "$APP_DIR/systemd/$u.service" /etc/systemd/system/
done
systemctl daemon-reload
systemctl enable agent-budget agent-mcp agent-controle agent-executeur

titre "Étapes manuelles"
cat <<EOF
  1. sudo nano $ETC_DIR/config.yaml   → github.proprietaire (ton identifiant GitHub), et relis le reste
  2. sudo nano $ETC_DIR/budget.env    → ANTHROPIC_API_KEY
  3. sudo nano $ETC_DIR/agent.env     → TELEGRAM_CONTROLE_TOKEN, TELEGRAM_CHAT_ID, GITHUB_TOKEN
  4. sudo systemctl restart agent-budget agent-mcp agent-controle agent-executeur
  5. sudo bash $ICI/verifier.sh
  6. Dans Telegram, envoie /aide au bot Contrôle.
Suite : sudo bash $ICI/05_hermes.sh
EOF
