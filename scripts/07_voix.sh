#!/usr/bin/env bash
# 07 — Synthèse vocale locale pour le projet vidéo : MOSS-TTS-Nano (Apache-2.0) en ONNX sur processeur.
# Idempotent, facultatif. Remplace l'essai de VoiceStudio sous Docker (docs/DECISIONS.md, D22 et D23) :
# retire son conteneur, ses données et Docker, puis installe le modèle dans $VOIX_DIR (root, lecture
# seule) et le lanceur /usr/local/bin/voix-nano. codeur n'a pas encore le droit de s'en servir.
# Usage : sudo bash /tmp/agent-vps-maj/scripts/07_voix.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
SOURCE="$(cd "$ICI/.." && pwd)"
CONF="$ETC_DIR/voix.conf"
[[ -d "$ETC_DIR" ]] || erreur "$ETC_DIR absent : lance d'abord 01_systeme.sh."
[[ -x "$UV_BIN" ]] || erreur "uv absent : lance d'abord 01_systeme.sh."

titre "Ce script va :"
cat <<EOF
  1. supprimer VoiceStudio s'il est là (conteneur, données, image, réglages), après confirmation ;
  2. désinstaller Docker, après confirmation (Hermes compte sur son absence, voir D15) ;
  3. installer $CONF s'il n'existe pas, puis MOSS-TTS-Nano au commit épinglé, avec un Python 3.12
     dédié et torch en version processeur ;
  4. télécharger les modèles ONNX (~0,5 Go) et installer le lanceur /usr/local/bin/voix-nano ;
  5. faire un essai de synthèse en français (temps et mémoire affichés).
EOF
confirmer "Continuer ?" || exit 1

titre "1. VoiceStudio"
if command -v docker >/dev/null 2>&1 && docker container inspect voicestudio >/dev/null 2>&1; then
  attention "Suppression définitive : conteneur voicestudio, volume voicestudio-data (moteurs et modèles), image."
  if confirmer "Supprimer VoiceStudio ?"; then
    docker rm -f voicestudio
    docker volume rm -f voicestudio-data
    mapfile -t images < <(docker image ls -q ghcr.io/debpalash/voicestudio)
    if (( ${#images[@]} )); then docker image rm -f "${images[@]}"; fi
  fi
else
  echo "Pas de conteneur voicestudio."
fi
rm -f "$ETC_DIR/voicestudio.conf" "$ETC_DIR/voicestudio.env"

titre "2. Docker"
if dpkg -s docker.io >/dev/null 2>&1; then
  if confirmer "Désinstaller Docker (paquet docker.io, installé pour VoiceStudio) ?"; then
    apt-get purge -y docker.io
  fi
else
  echo "Docker (docker.io) : absent."
fi

titre "3. MOSS-TTS-Nano"
if [[ -f "$CONF" ]]; then
  echo "$CONF existe déjà : conservé."
else
  install -o root -g root -m 644 "$SOURCE/config/voix.conf.example" "$CONF"
fi
# shellcheck source=/dev/null
. "$CONF"
: "${VOIX_DEPOT:?}" "${VOIX_COMMIT:?}" "${VOIX_DIR:?}" "${VOIX_CPU_THREADS:?}"
if [[ ! -d "$VOIX_DIR/.git" ]]; then
  git clone --quiet "$VOIX_DEPOT" "$VOIX_DIR"
fi
git -C "$VOIX_DIR" fetch --quiet origin
git -C "$VOIX_DIR" checkout --quiet --detach "$VOIX_COMMIT"
echo "Dépôt au commit $(git -C "$VOIX_DIR" rev-parse --short HEAD)."
PY="$VOIX_DIR/.venv/bin/python"
[[ -x "$PY" ]] || "$UV_BIN" venv --quiet --python 3.12 "$VOIX_DIR/.venv"
# torch 2.7.0 est exigé (et importé même en ONNX) : version processeur, bien plus légère que CUDA.
"$UV_BIN" pip install --python "$PY" --index-url https://download.pytorch.org/whl/cpu \
  "torch==2.7.0" "torchaudio==2.7.0"
"$UV_BIN" pip install --python "$PY" -e "$VOIX_DIR" soundfile huggingface_hub

titre "4. Modèles et lanceur"
# Même dossier et mêmes fichiers que le téléchargement automatique du dépôt (onnx_tts_runtime.py).
"$PY" - "$VOIX_DIR/models" <<'EOF'
import sys
from huggingface_hub import snapshot_download

racine = sys.argv[1]
for depot, motifs in (
    ("OpenMOSS-Team/MOSS-TTS-Nano-100M-ONNX", ["*.onnx", "*.data", "*.json", "tokenizer.model"]),
    ("OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX", ["*.onnx", "*.data", "*.json"]),
):
    snapshot_download(repo_id=depot, local_dir=f"{racine}/{depot.split('/')[1]}", allow_patterns=motifs)
    print(f"{depot} : présent.")
EOF
# Le moteur crée toujours <dépôt>/generated_audio au démarrage (mkdir exist_ok), même avec --output,
# qui reçoit seul le fichier : on le crée d'avance, sinon l'appel échoue dans ce dossier en lecture seule.
install -d -o root -g root -m 755 "$VOIX_DIR/generated_audio"
chown -R root:root "$VOIX_DIR"
chmod -R a+rX,go-w "$VOIX_DIR"
install -o root -g root -m 755 "$SOURCE/voix/voix-nano" /usr/local/bin/voix-nano

titre "5. Essai"
command -v /usr/bin/time >/dev/null 2>&1 || apt-get install -y time
essai="$(mktemp -d)"
trap 'rm -rf "$essai"' EXIT
echo "Il est vingt-trois heures. La salle est pleine, mais personne ne parle." > "$essai/texte.txt"
chown -R nobody:nogroup "$essai"
# Lancé en tant que nobody : vérifie que le modèle est lisible par un utilisateur sans droits.
if sudo -u nobody env HOME="$essai" /usr/bin/time -f "Durée : %e s — mémoire maximale : %M Ko" \
    /usr/local/bin/voix-nano --text-file "$essai/texte.txt" --output "$essai/essai.wav"; then
  [[ -s "$essai/essai.wav" ]] || erreur "aucun fichier audio produit."
  cp "$essai/essai.wav" /tmp/voix-essai.wav
  chmod 644 /tmp/voix-essai.wav
  echo "Essai réussi : /tmp/voix-essai.wav (voix intégrée au modèle, pour test seulement)."
else
  erreur "l'essai de synthèse a échoué (message ci-dessus)."
fi
