#!/usr/bin/env bash
# 01 — Paquets système, uv, utilisateurs et dossiers de l'agent. Idempotent.
# Usage : sudo bash 01_systeme.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
verifier_ubuntu

titre "Ce script va :"
cat <<'EOF'
  1. installer les paquets nécessaires (git, sqlite3, curl, jq, rsync, openssl, gnupg) ;
  2. installer uv (gestionnaire Python) dans /usr/local/bin s'il est absent ;
  3. créer les utilisateurs :
       agent-api  proxy de budget (détient la clé API Claude)
       agent      serveur MCP, bot Contrôle, exécuteur (détient le jeton GitHub)
       codeur     Claude Code (abonnement), sans accès à GitHub ni aux autres projets
  4. créer /srv/agent, /srv/agent-api, /home/codeur/projets, /etc/agent-vps avec les bons droits.
EOF
confirmer "Continuer ?" || exit 1

titre "1. Paquets"
apt-get update -q
apt-get install -y -q git sqlite3 curl jq rsync openssl gnupg ca-certificates

titre "2. uv"
if [[ -x "$UV_BIN" ]]; then
  echo "uv déjà installé : $("$UV_BIN" --version)"
else
  curl -LsSf https://astral.sh/uv/install.sh -o /tmp/uv-install.sh
  echo "Installateur téléchargé dans /tmp/uv-install.sh (tu peux le lire avant)."
  confirmer "Installer uv dans /usr/local/bin ?" || exit 1
  env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh /tmp/uv-install.sh
fi
install -d -m 755 "$UV_PYTHON_INSTALL_DIR" "$UV_CACHE_DIR"

titre "3. Utilisateurs"
creer_utilisateur_service agent-api
creer_utilisateur_service agent
if id codeur >/dev/null 2>&1; then
  echo "Utilisateur codeur : déjà présent."
else
  useradd --create-home --home-dir "$HOME_CODEUR" --shell /bin/bash codeur   # bash : outils de build
  passwd -l codeur >/dev/null                        # aucun mot de passe : pas de connexion
  echo "Utilisateur codeur : créé."
fi
for g in sudo adm; do                                # garantit l'absence de droits d'administration
  if id -nG codeur | tr ' ' '\n' | grep -qx "$g"; then gpasswd -d codeur "$g"; fi
done

titre "4. Dossiers"
dossier "$ETC_DIR" root root 755
dossier "$SRV_API" agent-api agent-api 750
dossier "$SRV_AGENT" agent agent 711                 # traversable, pas listable : la base reste privée
dossier "$SRV_AGENT/miroirs" agent codeur 2750       # codeur lit les miroirs (lecture seule)
dossier "$SRV_AGENT/consignes" agent codeur 2750     # codeur lit les consignes
dossier "$HOME_CODEUR" codeur codeur 711             # agent doit pouvoir traverser jusqu'aux projets
dossier "$HOME_CODEUR/projets" codeur agent 2750     # agent lit les branches produites (git fetch)
dossier "$SAUVEGARDES" root root 700
dossier "$LIB_DIR" root root 755

titre "Terminé"
echo "Suite : sudo bash $ICI/02_modele_local.sh"
