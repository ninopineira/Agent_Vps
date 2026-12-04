#!/usr/bin/env bash
# Fonctions et chemins partagés par les scripts du VPS. Ce fichier est « sourcé », jamais exécuté seul.
# shellcheck shell=bash
# shellcheck disable=SC2034  # variables utilisées par les scripts qui sourcent ce fichier

APP_DIR="/opt/agent-vps"                 # code Python et son environnement (root, lecture seule)
ETC_DIR="/etc/agent-vps"                 # configuration et secrets (root)
SRV_AGENT="/srv/agent"                   # tâches, miroirs git, consignes (utilisateur agent)
SRV_API="/srv/agent-api"                 # compteur de budget (utilisateur agent-api)
LIB_DIR="/usr/local/lib/agent-vps"       # lanceur agent-codeur (root)
HOME_CODEUR="/home/codeur"               # Claude Code et ses copies de travail
SAUVEGARDES="/var/backups/agent-vps"
UV_BIN="/usr/local/bin/uv"
export UV_PYTHON_INSTALL_DIR="/opt/uv-python"   # Python géré par uv, lisible par les services
export UV_CACHE_DIR="/var/cache/uv"

# Un script lancé depuis /home/<toi> fait échouer les commandes lancées sous un autre utilisateur
# (dossier courant illisible) : on se place toujours dans un dossier neutre.
cd /

titre() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
attention() { printf '\033[1;33m/!\\ %s\033[0m\n' "$*"; }
erreur() { printf '\033[1;31mERREUR : %s\033[0m\n' "$*" >&2; exit 1; }

# Demande une confirmation explicite ; toute réponse autre que « o » ou « oui » annule.
confirmer() {
  local reponse
  read -r -p "$1 [o/N] " reponse
  case "${reponse,,}" in
    o|oui) return 0 ;;
    *) echo "Annulé."; return 1 ;;
  esac
}

exiger_root() {
  [[ "${EUID}" -eq 0 ]] || erreur "ce script doit être lancé avec sudo (ou en root)."
}

verifier_ubuntu() {
  # shellcheck source=/dev/null
  . /etc/os-release
  if [[ "${ID:-}" != "ubuntu" ]]; then
    attention "système détecté : ${PRETTY_NAME:-inconnu}. Ces scripts sont écrits pour Ubuntu 24.04 LTS."
    confirmer "Continuer quand même ?" || exit 1
  fi
}

creer_groupe() {
  if getent group "$1" >/dev/null; then echo "Groupe $1 : déjà présent."; else groupadd --system "$1"; echo "Groupe $1 : créé."; fi
}

# Utilisateur de service : sans shell, sans mot de passe, dossier personnel dans /var/lib.
creer_utilisateur_service() {
  if id "$1" >/dev/null 2>&1; then
    echo "Utilisateur $1 : déjà présent."
  else
    useradd --system --create-home --home-dir "/var/lib/$1" --shell /usr/sbin/nologin "$1"
    echo "Utilisateur $1 : créé."
  fi
}

# Crée un dossier avec propriétaire, groupe et droits donnés (réappliqués à chaque passage).
dossier() {
  install -d -o "$2" -g "$3" -m "$4" "$1"
  echo "Dossier $1 : $2:$3 $4"
}

# Lit la valeur d'une variable CLE=valeur dans un fichier .env (vide si absente).
lire_valeur() {
  grep -E "^$2=" "$1" 2>/dev/null | tail -n1 | cut -d= -f2- || true
}

# Écrit CLE=valeur dans un fichier .env SEULEMENT si la valeur actuelle est vide (jamais affichée).
definir_si_vide() {
  local fichier="$1" cle="$2" valeur="$3"
  if [[ -n "$(lire_valeur "$fichier" "$cle")" ]]; then return 0; fi
  if grep -qE "^$cle=" "$fichier"; then
    sed -i "s|^$cle=.*|$cle=$valeur|" "$fichier"
  else
    printf '%s=%s\n' "$cle" "$valeur" >> "$fichier"
  fi
  echo "  $cle renseigné dans $fichier"
}

jeton() { openssl rand -hex 32; }

# Transcription locale des vocaux d'Hermes (section stt de hermes/config.yaml). Idempotent.
installer_voix_hermes() {
  # ffmpeg : conversion des vocaux Telegram avant transcription ; l'installateur d'Hermes ne le pose pas.
  if command -v ffmpeg >/dev/null 2>&1; then
    echo "ffmpeg : déjà présent."
  else
    apt-get install -y ffmpeg
  fi
  # faster-whisper : extra « voice » d'Hermes, installé par son propre gestionnaire (pas pip).
  if sudo -u hermes -i hermes pm install --extra voice; then
    echo "Extra voice d'Hermes : installé."
  else
    attention "Échec de « hermes pm install --extra voice » : lance « sudo -u hermes -i hermes pm doctor »."
  fi
}
