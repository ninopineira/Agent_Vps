#!/usr/bin/env bash
# 03 — Claude Code pour l'utilisateur codeur : paquet officiel signé (apt), lanceur agent-codeur,
# règle sudoers, réglages verrouillés (managed settings). Idempotent.
# Usage : sudo bash 03_claude_code.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
SRC="$ICI/../claude"
EMPREINTE="31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE"   # clé de signature des versions de Claude Code
[[ -f "$SRC/agent-codeur" ]] || erreur "dossier claude/ introuvable à côté des scripts."
id codeur >/dev/null 2>&1 || erreur "utilisateur codeur absent : lance d'abord 01_systeme.sh."

titre "Ce script va :"
cat <<'EOF'
  1. installer Claude Code depuis le dépôt apt officiel d'Anthropic (canal stable, signé) ;
  2. installer le lanceur /usr/local/lib/agent-vps/agent-codeur et /etc/agent-vps/codeur.conf ;
  3. autoriser agent à lancer CE SEUL programme en tant que codeur (sudoers, vérifié par visudo) ;
  4. verrouiller les réglages de Claude Code (/etc/claude-code/managed-settings.json) ;
  5. créer /etc/agent-vps/claude.env (root:codeur 640) pour le jeton de ton abonnement.
EOF
confirmer "Continuer ?" || exit 1

titre "1. Claude Code (apt, canal stable)"
if ! [[ -f /etc/apt/sources.list.d/claude-code.list ]]; then
  install -d -m 0755 /etc/apt/keyrings
  curl -fsSL https://downloads.claude.ai/keys/claude-code.asc -o /etc/apt/keyrings/claude-code.asc
  trouvee="$(gpg --show-keys --with-colons /etc/apt/keyrings/claude-code.asc | awk -F: '/^fpr/ {print $10; exit}')"
  [[ "$trouvee" == "$EMPREINTE" ]] || { rm -f /etc/apt/keyrings/claude-code.asc; erreur "empreinte de clé inattendue : $trouvee"; }
  echo "deb [signed-by=/etc/apt/keyrings/claude-code.asc] https://downloads.claude.ai/claude-code/apt/stable stable main" \
    > /etc/apt/sources.list.d/claude-code.list
  apt-get update -q
fi
apt-get install -y -q claude-code
echo "Version : $(sudo -u codeur claude --version)"

titre "2. Lanceur et configuration de codeur"
install -o root -g root -m 755 "$SRC/agent-codeur" "$LIB_DIR/agent-codeur"
if [[ -f "$ETC_DIR/codeur.conf" ]]; then
  echo "$ETC_DIR/codeur.conf existe déjà : conservé."
else
  install -o root -g root -m 644 "$SRC/codeur.conf.example" "$ETC_DIR/codeur.conf"
fi
# shellcheck source=/dev/null
. "$ETC_DIR/codeur.conf"
sudo -u codeur git config --global user.name "$GIT_NOM"      # commits faits par Claude Code lui-même
sudo -u codeur git config --global user.email "$GIT_EMAIL"
sudo -u codeur git config --global init.defaultBranch main

titre "3. Règle sudoers"
tmp="$(mktemp)"
cp "$SRC/sudoers-agent-vps" "$tmp"
visudo -cf "$tmp" >/dev/null || { rm -f "$tmp"; erreur "règle sudoers invalide"; }
install -o root -g root -m 440 "$tmp" /etc/sudoers.d/agent-vps
rm -f "$tmp"
sudo -l -U agent

titre "4. Réglages verrouillés de Claude Code"
install -d -o root -g root -m 755 /etc/claude-code
install -o root -g root -m 644 "$SRC/managed-settings.json" /etc/claude-code/managed-settings.json

titre "5. Jeton de l'abonnement"
if [[ -f "$ETC_DIR/claude.env" ]]; then
  echo "$ETC_DIR/claude.env existe déjà : conservé."
else
  install -o root -g codeur -m 640 "$SRC/claude.env.example" "$ETC_DIR/claude.env"
fi
chown root:codeur "$ETC_DIR/claude.env"; chmod 640 "$ETC_DIR/claude.env"

titre "Étape manuelle"
cat <<EOF
  Sur TON PC (navigateur) : claude setup-token   → copie le jeton affiché.
  Puis ici : sudo nano $ETC_DIR/claude.env      → CLAUDE_CODE_OAUTH_TOKEN=<le jeton>
  Test : sudo -u codeur bash -c 'set -a; . $ETC_DIR/claude.env; cd /tmp && claude -p "Réponds uniquement OK"'
Suite : sudo bash $ICI/04_application.sh
EOF
