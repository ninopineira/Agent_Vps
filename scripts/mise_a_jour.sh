#!/usr/bin/env bash
# Met à jour l'agent depuis l'archive déposée par pc/deploiement.ps1 : sauvegarde des bases, code,
# environnement Python, lanceur codeur, configuration épinglée d'Hermes, services. Idempotent.
# Ne touche jamais aux secrets ni à /etc/agent-vps/config.yaml.
# Usage : sudo bash /tmp/agent-vps-maj/scripts/mise_a_jour.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
SOURCE="$(cd "$ICI/.." && pwd)"
[[ -f "$SOURCE/uv.lock" && -d "$SOURCE/agent_vps" ]] || erreur "$SOURCE ne contient pas l'application."
SERVICES=(agent-budget agent-mcp agent-controle agent-executeur hermes-gateway)

titre "Ce script va :"
cat <<EOF
  1. sauvegarder agent.db et budget.db dans $SAUVEGARDES ;
  2. remplacer le code de $APP_DIR par $SOURCE et resynchroniser Python ;
  3. réinstaller le lanceur codeur, les réglages verrouillés de Claude Code et les unités systemd ;
  4. réinstaller la configuration épinglée d'Hermes et la transcription des vocaux (si Hermes est installé) ;
  5. redémarrer les services actifs.
  Une tâche Claude Code en cours sera interrompue (marquée en échec) : vérifie avec /taches avant.
EOF
confirmer "Continuer ?" || exit 1

titre "1. Sauvegarde"
cible="$SAUVEGARDES/$(date -u +%Y-%m-%dT%H%M)"
install -d -m 700 "$cible"
for base in "$SRV_AGENT/agent.db" "$SRV_API/budget.db"; do
  [[ -f "$base" ]] && sqlite3 "file:$base?mode=ro" ".backup '$cible/$(basename "$base")'" && echo "Sauvegardé : $base"
done
find "$SAUVEGARDES" -mindepth 1 -maxdepth 1 -type d -mtime +30 -exec rm -rf {} +

titre "2. Code et Python"
rsync -a --delete --chown=root:root --chmod=D755,F644 --exclude '.venv/' --exclude '.git/' "$SOURCE/" "$APP_DIR/"
cd "$APP_DIR"
"$UV_BIN" sync --frozen --no-dev --python 3.12
chmod -R a+rX "$APP_DIR/.venv"
cd /

titre "3. Lanceur codeur et services"
install -o root -g root -m 755 "$APP_DIR/claude/agent-codeur" "$LIB_DIR/agent-codeur"
install -o root -g root -m 644 "$APP_DIR/claude/managed-settings.json" /etc/claude-code/managed-settings.json
tmp="$(mktemp)"; cp "$APP_DIR/claude/sudoers-agent-vps" "$tmp"
visudo -cf "$tmp" >/dev/null && install -o root -g root -m 440 "$tmp" /etc/sudoers.d/agent-vps
rm -f "$tmp"
for u in agent-budget agent-mcp agent-controle agent-executeur; do
  install -o root -g root -m 644 "$APP_DIR/systemd/$u.service" /etc/systemd/system/
done

titre "4. Hermes"
if [[ -f /etc/hermes/config.yaml ]] && id hermes >/dev/null 2>&1; then
  if grep -qE '^\s+trading:' /etc/hermes/config.yaml; then
    attention "Le bloc trading est actif dans /etc/hermes/config.yaml : il sera remis en commentaire."
    attention "Pense à le décommenter de nouveau après la mise à jour."
  fi
  install -o root -g root -m 644 "$APP_DIR/hermes/config.yaml" /etc/hermes/config.yaml
  install -o hermes -g hermes -m 644 "$APP_DIR/hermes/SOUL.md" /home/hermes/.hermes/SOUL.md
  cp -r "$APP_DIR/hermes/projets/." /home/hermes/.hermes/projets/
  chown -R hermes:hermes /home/hermes/.hermes/projets
  installer_voix_hermes
  HERMES_BIN="$(sudo -u hermes -i bash -lc 'command -v hermes')"
  sed "s|@HERMES_BIN@|$HERMES_BIN|" "$APP_DIR/systemd/hermes-gateway.service" > /etc/systemd/system/hermes-gateway.service
  chmod 644 /etc/systemd/system/hermes-gateway.service
else
  echo "Hermes non installé : rien à faire."
fi
systemctl daemon-reload

titre "5. Redémarrage"
for s in "${SERVICES[@]}"; do
  if systemctl is-active --quiet "$s"; then systemctl restart "$s"; echo "redémarré : $s"; fi
done
echo "Mise à jour terminée. Vérification : sudo bash $APP_DIR/scripts/verifier.sh"
