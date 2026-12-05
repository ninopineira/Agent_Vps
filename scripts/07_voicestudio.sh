#!/usr/bin/env bash
# 07 — VoiceStudio (synthèse vocale locale) dans un conteneur Docker. Idempotent, facultatif.
# Étape 1 du projet vidéo (docs/DECISIONS.md, D22) : servir l'interface sur 127.0.0.1 pour installer
# les moteurs de voix et les comparer à la main. Aucun utilisateur n'est ajouté au groupe docker
# (équivalent root) ; codeur n'y a pas encore accès.
# Usage : sudo bash /tmp/agent-vps-maj/scripts/07_voicestudio.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
verifier_ubuntu
SOURCE="$(cd "$ICI/.." && pwd)"
CONF="$ETC_DIR/voicestudio.conf"
SECRETS="$ETC_DIR/voicestudio.env"
NOM="voicestudio"                              # nom du conteneur
VOLUME="voicestudio-data"                      # base, voix, réglages et modèles (survit au conteneur)
[[ -d "$ETC_DIR" ]] || erreur "$ETC_DIR absent : lance d'abord 01_systeme.sh."

titre "Ce script va :"
cat <<EOF
  1. installer Docker (paquet docker.io d'Ubuntu) s'il est absent ;
  2. installer $CONF (réglages) et $SECRETS (clé générée, jamais affichée) s'ils n'existent pas ;
  3. télécharger l'image de VoiceStudio et lancer le conteneur « $NOM » sur 127.0.0.1 seulement,
     avec des plafonds de mémoire et de processeur, redémarré automatiquement ;
  4. attendre qu'il réponde (le premier démarrage télécharge plusieurs Go de modèles).
EOF
confirmer "Continuer ?" || exit 1

titre "1. Docker"
if command -v docker >/dev/null 2>&1; then
  echo "Docker : déjà présent."
else
  apt-get update
  apt-get install -y docker.io
fi
systemctl enable --now docker

titre "2. Réglages et clé"
if [[ -f "$CONF" ]]; then
  echo "$CONF existe déjà : conservé."
else
  install -o root -g root -m 644 "$SOURCE/config/voicestudio.conf.example" "$CONF"
fi
if [[ ! -f "$SECRETS" ]]; then
  install -o root -g root -m 600 "$SOURCE/config/voicestudio.env.example" "$SECRETS"
fi
chmod 600 "$SECRETS"
definir_si_vide "$SECRETS" OMNIVOICE_API_KEY "$(jeton)"
# shellcheck source=/dev/null
. "$CONF"
: "${VOICESTUDIO_IMAGE:?}" "${VOICESTUDIO_PORT:?}" "${VOICESTUDIO_MEMOIRE:?}" "${VOICESTUDIO_CPUS:?}" "${VOICESTUDIO_ATTENTE:?}"

titre "3. Conteneur"
lancer() {
  docker pull "$VOICESTUDIO_IMAGE"
  # --memory-swap = --memory : pas de swap pour le conteneur non plus.
  docker run -d --name "$NOM" --restart unless-stopped \
    -p "127.0.0.1:$VOICESTUDIO_PORT:3900" \
    --memory "$VOICESTUDIO_MEMOIRE" --memory-swap "$VOICESTUDIO_MEMOIRE" --cpus "$VOICESTUDIO_CPUS" \
    --security-opt no-new-privileges:true \
    --env-file "$SECRETS" \
    -e OMNIVOICE_DATA_DIR=/app/omnivoice_data \
    -e OMNIVOICE_ANALYTICS_DISABLED=1 \
    -v "$VOLUME:/app/omnivoice_data" \
    "$VOICESTUDIO_IMAGE"
}
if docker container inspect "$NOM" >/dev/null 2>&1; then
  actuelle="$(docker container inspect -f '{{.Config.Image}}' "$NOM")"
  if [[ "$actuelle" == "$VOICESTUDIO_IMAGE" ]]; then
    echo "Conteneur $NOM : déjà présent ($actuelle), conservé."
    docker start "$NOM" >/dev/null
  else
    attention "Conteneur $NOM sur $actuelle ; $CONF demande $VOICESTUDIO_IMAGE."
    attention "Le recréer garde le volume $VOLUME, mais un moteur installé hors de ce volume serait à réinstaller."
    if confirmer "Recréer le conteneur avec la nouvelle image ?"; then
      docker rm -f "$NOM"
      lancer
    fi
  fi
else
  lancer
fi

titre "4. Démarrage"
adresse="http://127.0.0.1:$VOICESTUDIO_PORT/health"
debut=$SECONDS
until curl -sf "$adresse" >/dev/null; do
  if (( SECONDS - debut > VOICESTUDIO_ATTENTE )); then
    attention "Pas de réponse sur $adresse après $VOICESTUDIO_ATTENTE s."
    attention "Regarde « sudo docker logs --tail 50 $NOM » et « sudo docker stats --no-stream $NOM »."
    exit 1
  fi
  echo "En attente de VoiceStudio ($(( SECONDS - debut )) s)…"
  sleep 15
done
echo "VoiceStudio répond : $(curl -sf "$adresse")"

titre "Suite : interface et essai des voix"
cat <<EOF
Depuis ton PC, ouvre un tunnel (laisse la fenêtre ouverte) :
    ssh -N -L $VOICESTUDIO_PORT:127.0.0.1:$VOICESTUDIO_PORT <toi>@<adresse du VPS>
puis va sur http://localhost:$VOICESTUDIO_PORT . Clé demandée par l'interface :
    sudo grep OMNIVOICE_API_KEY $SECRETS
Procédure d'essai des voix : docs/UTILISATION.md, section « Vidéos : essai des voix ».
EOF
