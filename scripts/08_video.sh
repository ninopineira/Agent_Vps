#!/usr/bin/env bash
# 08 — Vidéos 3D (skills video-3d-ville et video-3d-absurde) sur le VPS. Idempotent, facultatif.
# Installe Blender pour Linux (archive officielle vérifiée), un Python avec faster-whisper (minutage des
# mots de la voix MOSS-TTS-Nano, 07_voix.sh), la banque de voix envoyée par deploiement.ps1 -Voix, les
# skills du dépôt pour codeur, les dossiers de travail, puis MESURE la vitesse de rendu (le VPS n'a pas
# de carte graphique) pour choisir le moteur. Voir docs/DECISIONS.md, D24.
# Usage : sudo bash /tmp/agent-vps-maj/scripts/08_video.sh [/tmp/agent-vps-voix.tgz]
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
SOURCE="$(cd "$ICI/.." && pwd)"
ARCHIVE_VOIX="${1:-/tmp/agent-vps-voix.tgz}"
CONF="$ETC_DIR/video.conf"
CONF_CODEUR="$ETC_DIR/codeur.conf"
SKILLS="$HOME_CODEUR/.claude/skills"
VOIX_VALIDE='^[a-z0-9][a-z0-9_-]{0,40}\.(wav|txt)$'
[[ -d "$SOURCE/video/skills" ]] || erreur "$SOURCE ne contient pas video/skills."
[[ -f "$CONF_CODEUR" ]] || erreur "$CONF_CODEUR absent : lance d'abord 03_claude_code.sh."
[[ -x "$UV_BIN" ]] || erreur "uv absent : lance d'abord 01_systeme.sh."
[[ -x /usr/local/bin/voix-nano ]] || erreur "voix-nano absent : lance d'abord 07_voix.sh."
grep -q 'rendre)' "$LIB_DIR/agent-codeur" || erreur "agent-codeur trop ancien : lance d'abord mise_a_jour.sh."

c() { sudo -u codeur -H "$@"; }              # commande lancée en tant que codeur
# Dossier de root (700) : archive de voix et journaux. root n'écrit jamais dans les dossiers de codeur
# (un lien symbolique posé là pourrait le rediriger) : tout ce qui s'y fait passe par c.
attente="$(mktemp -d)"
trap 'rm -rf "$attente"' EXIT

titre "Ce script va :"
cat <<EOF
  1. installer ffmpeg, xvfb et les bibliothèques de Blender (apt) ;
  2. installer $CONF s'il n'existe pas, puis Blender pour Linux dans /opt (somme SHA-256 vérifiée) ;
  3. installer un Python avec faster-whisper et son modèle (~0,5 Go) ;
  4. installer la banque de voix de $ARCHIVE_VOIX (si présente) et les skills video-3d-* pour codeur ;
  5. créer les dossiers de travail, le lanceur video-blender, et autoriser ffmpeg/ffprobe à Claude Code
     (après confirmation) ;
  6. mesurer le rendu (Cycles, Eevee, Eevee dans un écran virtuel), puis te faire choisir le moteur ;
  7. faire un essai complet (voix + images de contrôle) si la banque contient une voix.
EOF
confirmer "Continuer ?" || exit 1

titre "1. Paquets"
apt-get install -y --no-install-recommends ffmpeg jq xz-utils xvfb xauth time \
  libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 libegl1 \
  libgl1-mesa-dri libglx-mesa0

titre "2. Configuration et Blender"
if [[ -f "$CONF" ]]; then
  echo "$CONF existe déjà : conservé."
else
  install -o root -g root -m 644 "$SOURCE/config/video.conf.example" "$CONF"
fi
# shellcheck source=/dev/null
. "$CONF"
: "${BLENDER_VERSION:?}" "${BLENDER_DIR:?}" "${VIDEO_PY_DIR:?}" "${VIDEO_WHISPER:?}" "${VIDEO_WHISPER_DEPOT:?}"
: "${VIDEO_VOIX_DIR:?}" "${RENDUS:?}" "${VIDEO_FILS:?}" "${VIDEO_NICE:?}"
cible="/opt/blender-$BLENDER_VERSION"
if [[ -x "$cible/blender" ]]; then
  echo "Blender $BLENDER_VERSION : déjà présent."
else
  serie="${BLENDER_VERSION%.*}"                              # 5.3.0 -> 5.3
  base="https://download.blender.org/release/Blender$serie"
  fichier="blender-$BLENDER_VERSION-linux-x64.tar.xz"
  cache="/var/cache/agent-vps-video"
  install -d -m 755 "$cache"
  curl -fL --retry 3 -o "$cache/$fichier" "$base/$fichier"
  curl -fL --retry 3 -o "$cache/blender.sha256" "$base/blender-$BLENDER_VERSION.sha256"
  grep -E "[[:space:]]$fichier\$" "$cache/blender.sha256" > "$cache/attendu.sha256" \
    || erreur "somme de $fichier absente de blender-$BLENDER_VERSION.sha256"
  (cd "$cache" && sha256sum -c attendu.sha256) || erreur "somme SHA-256 incorrecte : archive refusée."
  rm -rf "$cible.tmp"
  install -d -m 755 "$cible.tmp"
  tar -xJf "$cache/$fichier" -C "$cible.tmp" --strip-components=1 --no-same-owner
  mv "$cible.tmp" "$cible"
  rm -f "$cache/$fichier"
fi
chown -R root:root "$cible"
chmod -R a+rX,go-w "$cible"
ln -sfn "$cible" "$BLENDER_DIR"
"$BLENDER_DIR/blender" --version | head -n1
install -o root -g root -m 755 "$SOURCE/video/video-blender" /usr/local/bin/video-blender

titre "3. Python des skills (faster-whisper)"
PY="$VIDEO_PY_DIR/.venv/bin/python"
[[ -x "$PY" ]] || "$UV_BIN" venv --quiet --python 3.12 "$VIDEO_PY_DIR/.venv"
"$UV_BIN" pip install --python "$PY" faster-whisper huggingface_hub
"$PY" - "$VIDEO_WHISPER_DEPOT" "$VIDEO_WHISPER" <<'EOF'
import sys
from huggingface_hub import snapshot_download

snapshot_download(repo_id=sys.argv[1], local_dir=sys.argv[2])
print(f"{sys.argv[1]} : présent dans {sys.argv[2]}.")
EOF
chown -R root:root "$VIDEO_PY_DIR"
chmod -R a+rX,go-w "$VIDEO_PY_DIR"

titre "4. Banque de voix et skills"
install -d -o root -g root -m 755 "$VIDEO_VOIX_DIR"
if [[ -f "$ARCHIVE_VOIX" ]]; then
  install -d -m 700 "$attente/voix"
  tar -xzf "$ARCHIVE_VOIX" -C "$attente/voix" --no-same-owner --no-same-permissions
  speciaux="$(find "$attente/voix" -mindepth 1 ! -type f)"
  [[ -z "$speciaux" ]] || erreur "dossiers, liens ou fichiers spéciaux refusés dans l'archive :"$'\n'"$speciaux"
  for f in "$attente"/voix/*; do
    [[ "$(basename "$f")" =~ $VOIX_VALIDE ]] || erreur "nom refusé dans la banque : $(basename "$f")"
  done
  install -o root -g root -m 644 "$attente"/voix/* "$VIDEO_VOIX_DIR/"
  rm -f "$ARCHIVE_VOIX"
  echo "Voix installées."
else
  echo "Pas d'archive $ARCHIVE_VOIX : banque inchangée (envoie-la avec pc/deploiement.ps1 -Voix)."
fi
echo "Banque $VIDEO_VOIX_DIR :"
find "$VIDEO_VOIX_DIR" -maxdepth 1 -type f -printf '  %f\n' | sort
# Skills du dépôt (version VPS), écrits EN TANT QUE codeur, comme 06_skills.sh. Ils remplacent ceux du
# même nom ; les autres skills de codeur sont gardés.
c mkdir -p "$SKILLS"
c chmod 700 "$HOME_CODEUR/.claude"
for d in "$SOURCE"/video/skills/*/; do
  nom="$(basename "$d")"
  [[ "$nom" =~ ^video-[a-z0-9-]{1,40}$ && -f "$d/SKILL.md" ]] || erreur "skill invalide : $nom"
  c rm -rf "${SKILLS:?}/$nom"
  c tar -xf - -C "$SKILLS" --no-same-owner < <(tar -C "$SOURCE/video/skills" -cf - "$nom")
  echo "Skill installé : $nom"
done
c chmod -R u+rwX,go-rwx "$SKILLS"

titre "5. Dossiers, droits de Claude Code"
[[ ! -L "$RENDUS" ]] || erreur "$RENDUS est un lien symbolique : refusé."
dossier "$RENDUS" codeur agent 2750          # un sous-dossier par tâche, lisible par l'exécuteur
dossier "$SRV_AGENT/videos" agent agent 750  # copies en attente d'envoi par le bot Contrôle
if grep -qE '^OUTILS="[^"]*Bash\(ffprobe \*\)' "$CONF_CODEUR"; then
  echo "ffmpeg et ffprobe déjà autorisés à Claude Code."
elif confirmer "Autoriser Bash(ffmpeg *) et Bash(ffprobe *) à Claude Code (planche des images de contrôle) ?"; then
  cp -p "$CONF_CODEUR" "$CONF_CODEUR.avant-video"
  sed -i 's/^OUTILS="/OUTILS="Bash(ffmpeg *),Bash(ffprobe *),/' "$CONF_CODEUR"
  echo "Ajouté (ancienne version : $CONF_CODEUR.avant-video)."
fi

titre "6. Mesure du rendu"
# Premier plan de l'exemple de video-3d-ville (port, foule) : 24 images en 1080x1920, 24 échantillons,
# construction de la scène comprise. Lancé en tant que codeur, comme le vrai rendu.
mesure="$RENDUS/mesure"
c rm -rf "$mesure"
c mkdir -p "$mesure"
c "$PY" - "$SKILLS/video-3d-ville/assets/story.example.json" "$mesure/timing.json" <<'EOF'
import json
import sys

n = len(json.load(open(sys.argv[1], encoding="utf-8"))["shots"])
plan = {"frames": 24, "words": [], "start": 0.0, "dur": 0.6}
json.dump({"fps": 30, "lead": 0.15, "total": 0.8, "shots": [plan] * n}, open(sys.argv[2], "w"))
EOF
declare -A resultats=()
essayer() {                                  # essayer <libellé> <moteur> [xvfb-run…]
  local libelle="$1" moteur="$2"; shift 2
  local sortie="$mesure/$libelle" journal="$attente/$libelle.log" debut fin n
  c mkdir -p "$sortie"
  echo "--- $libelle (30 min au plus)"
  debut=$(date +%s)
  # timeout juste devant Blender : placé devant xvfb-run, il ne tuait que ce script, qui attend
  # Blender avant de traiter le signal (la mesure dépassait alors les 30 min).
  if c /usr/bin/time -f "    mémoire maximale : %M Ko" nice -n "$VIDEO_NICE" \
      "$@" timeout -k 30 1800 "$BLENDER_DIR/blender" -b --factory-startup -P "$SKILLS/video-3d-ville/scripts/scene3d.py" -- \
      --story "$SKILLS/video-3d-ville/assets/story.example.json" --timing "$mesure/timing.json" \
      --out "$sortie" --out-stills "$sortie" --only 0 --engine "$moteur" --threads "$VIDEO_FILS" \
      > "$journal" 2>&1; then
    fin=$(date +%s)
    n="$(c find "$sortie/00" -name '*.jpg' | wc -l)"
    if [[ "$n" -eq 24 ]]; then
      resultats[$libelle]=$(( (fin - debut) * 100 / 24 ))   # centièmes de seconde par image
      printf '    %s s par image (24 images en %s s)\n' "$(( resultats[$libelle] / 100 )).$(( resultats[$libelle] % 100 ))" "$(( fin - debut ))"
      grep -h "mémoire maximale" "$journal" || true
      c ffmpeg -v error -y -i "$sortie/00/0012.jpg" -vf scale=270:-1 "/tmp/video-mesure-$libelle.jpg" || true
      return 0
    fi
  fi
  attention "$libelle : échec. Fin du journal :"
  tail -n 8 "$journal" | sed 's/^/    /'
}
essayer cycles cycles
essayer eevee eevee
essayer eevee-xvfb eevee xvfb-run -a -s "-screen 0 1280x1024x24"
echo
echo "Estimation du rendu final (30 i/s), d'après la mesure :"
for libelle in "${!resultats[@]}"; do
  cs=${resultats[$libelle]}
  printf '  %-11s 30 s de vidéo ≈ %s min ; 90 s ≈ %s min\n' "$libelle" "$(( cs * 900 / 100 / 60 ))" "$(( cs * 2700 / 100 / 60 ))"
done
echo "Images de contrôle (à rapatrier pour les comparer) : /tmp/video-mesure-*.jpg"
echo "Moteur actuel : VIDEO_MOTEUR=$VIDEO_MOTEUR, VIDEO_XVFB=$VIDEO_XVFB"
read -r -p "Moteur à garder [cycles / eevee / eevee-xvfb / Entrée = inchangé] : " choix
case "$choix" in
  cycles)     sed -i 's/^VIDEO_MOTEUR=.*/VIDEO_MOTEUR="cycles"/; s/^VIDEO_XVFB=.*/VIDEO_XVFB=0/' "$CONF" ;;
  eevee)      sed -i 's/^VIDEO_MOTEUR=.*/VIDEO_MOTEUR="eevee"/; s/^VIDEO_XVFB=.*/VIDEO_XVFB=0/' "$CONF" ;;
  eevee-xvfb) sed -i 's/^VIDEO_MOTEUR=.*/VIDEO_MOTEUR="eevee"/; s/^VIDEO_XVFB=.*/VIDEO_XVFB=1/' "$CONF" ;;
  *)          echo "Inchangé." ;;
esac
c rm -rf "$mesure/cycles" "$mesure/eevee" "$mesure/eevee-xvfb"

titre "7. Essai complet (voix + images de contrôle)"
premiere="$(find "$VIDEO_VOIX_DIR" -maxdepth 1 -name '*.wav' -printf '%f\n' | sort | head -n1)"
if [[ -z "$premiere" ]]; then
  attention "Banque de voix vide : essai sauté. Envoie des voix (deploiement.ps1 -Voix), puis relance ce script."
else
  voix="${premiere%.wav}"
  essai="$RENDUS/essai"
  c rm -rf "$essai"
  c mkdir -p "$essai"
  # Les deux premiers plans de l'exemple, avec la première voix de la banque.
  c "$PY" - "$SKILLS/video-3d-ville/assets/story.example.json" "$essai/story.json" "$voix" <<'EOF'
import json
import sys

story = json.load(open(sys.argv[1], encoding="utf-8"))
story.update(voice=sys.argv[3], shots=story["shots"][:2])
json.dump(story, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
EOF
  # Relu (le moteur vient peut-être de changer) ; mêmes variables que agent-codeur (env_video).
  # shellcheck source=/dev/null
  . "$CONF"
  if c env VIDEO_PY="$PY" BLENDER=/usr/local/bin/video-blender VOIX_NANO=/usr/local/bin/voix-nano \
      VIDEO_WHISPER="$VIDEO_WHISPER" VIDEO_VOIX_DIR="$VIDEO_VOIX_DIR" VIDEO_MOTEUR="$VIDEO_MOTEUR" \
      VIDEO_FILS="$VIDEO_FILS" /usr/bin/time -f "Durée : %e s — mémoire maximale : %M Ko" \
      python3 "$SKILLS/video-3d-ville/scripts/make.py" story.json --dir "$essai" --stills; then
    jq -r '.shots[] | "  \(.dur) s : " + ([.words[] | "\(.[0])@\(.[1])"] | join(" "))' "$essai/voice/timing.json"
    c cp "$essai/voice/00.wav" /tmp/video-essai-voix.wav
    c ffmpeg -v error -y -i "$essai/stills/s00.jpg" -vf scale=360:-1 /tmp/video-essai-image.jpg
    echo "Essai réussi : /tmp/video-essai-voix.wav et /tmp/video-essai-image.jpg (voix : $voix)."
  else
    attention "L'essai a échoué (message ci-dessus)."
  fi
fi

titre "Suite"
cat <<EOF
  1. Si ce n'est pas fait, active la section video de /etc/agent-vps/config.yaml :
       video:
         projets: [videos]
         rendus: $RENDUS
         envois: $SRV_AGENT/videos
         duree_max_rendu_min: 480
     puis : sudo systemctl restart agent-executeur agent-controle
  2. Demande une vidéo à Hermes (projet « videos »), confirme dans le bot Contrôle.
EOF
