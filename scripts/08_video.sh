#!/usr/bin/env bash
# 08 — Vidéos 2D (skill video-2d-histoire) sur le VPS. Idempotent, facultatif.
# Retire d'abord l'ancienne chaîne 3D (Blender, MOSS-TTS-Nano, faster-whisper, banque de voix, skills
# video-3d-*), puis installe un Python avec Playwright (version épinglée) et son Chromium sans écran,
# la clé Azure (voix), la skill du dépôt pour codeur, les dossiers de travail, la voix clonée du créateur
# (facultatif : Chatterbox et Whisper sur le processeur) et fait un essai complet.
# Voir docs/DECISIONS.md, D27 et D31.
# Usage : sudo bash /tmp/agent-vps-maj/scripts/08_video.sh
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
SOURCE="$(cd "$ICI/.." && pwd)"
CONF="$ETC_DIR/video.conf"
AZURE="$ETC_DIR/azure-voix.env"
CONF_CODEUR="$ETC_DIR/codeur.conf"
SKILLS="$HOME_CODEUR/.claude/skills"
SKILL="video-2d-histoire"
[[ -f "$SOURCE/video/skills/$SKILL/SKILL.md" ]] || erreur "$SOURCE ne contient pas video/skills/$SKILL."
[[ -f "$CONF_CODEUR" ]] || erreur "$CONF_CODEUR absent : lance d'abord 03_claude_code.sh."
[[ -x "$UV_BIN" ]] || erreur "uv absent : lance d'abord 01_systeme.sh."
grep -q '^alleger()' "$LIB_DIR/agent-codeur" || erreur "agent-codeur trop ancien : lance d'abord mise_a_jour.sh."

c() { sudo -u codeur -H "$@"; }              # commande lancée en tant que codeur
# root n'écrit jamais dans les dossiers de codeur (un lien symbolique posé là pourrait le rediriger) :
# tout ce qui s'y fait passe par c.

titre "Ce script va :"
cat <<EOF
  1. supprimer l'ancienne chaîne 3D si elle est là (après confirmation) : Blender, xvfb, MOSS-TTS-Nano
     (voix-nano), faster-whisper, banque de voix, skills video-3d-* de codeur ;
  2. installer ffmpeg et jq (apt), puis $CONF (l'ancien est mis de côté s'il est celui de la 3D) ;
  3. installer un Python avec Playwright, ses dépendances système (apt) et Chromium sans écran ;
  4. préparer $AZURE (clé Azure Speech, root:codeur 640) ;
  5. installer la skill $SKILL pour codeur, les dossiers de travail, et autoriser ffmpeg/ffprobe à
     Claude Code (après confirmation) ;
  6. voix clonée (facultatif, après confirmation) : Python 3.11 avec Chatterbox et Whisper dans
     /opt/agent-vps-voix (~6 Go de disque), modèles téléchargés une fois, extrait de ta voix ;
  7. faire un essai : images de l'exemple, puis voix (Azure ou clonée) et vidéo complète, avec le temps
     et la mémoire utilisés.
EOF
confirmer "Continuer ?" || exit 1

titre "1. Ancienne chaîne 3D"
anciens=()
for f in /opt/blender /opt/blender-* /usr/local/bin/video-blender /var/cache/agent-vps-video \
         /opt/moss-tts-nano /usr/local/bin/voix-nano "$ETC_DIR/voix.conf" /usr/local/share/agent-vps/voix \
         /opt/agent-vps-video/whisper-small; do
  if [[ -e "$f" || -L "$f" ]]; then anciens+=("$f"); fi
done
skills3d=()
for d in "$SKILLS"/video-3d-*; do
  if [[ -d "$d" ]]; then skills3d+=("$(basename "$d")"); fi
done
xvfb=0
if dpkg -s xvfb >/dev/null 2>&1; then xvfb=1; fi
if (( ${#anciens[@]} + ${#skills3d[@]} + xvfb == 0 )); then
  echo "Rien à retirer."
else
  for f in "${anciens[@]}"; do echo "  $f"; done
  for nom in "${skills3d[@]}"; do echo "  skill de codeur : $nom"; done
  if (( xvfb )); then echo "  paquet xvfb (écran virtuel de Blender)"; fi
  if confirmer "Supprimer définitivement ces éléments de la chaîne 3D ?"; then
    for f in "${anciens[@]}"; do
      # L'ancien Python des skills (faster-whisper) occupait le même dossier que le nouveau : refait à neuf.
      if [[ "$f" == /opt/agent-vps-video/whisper-small ]]; then f=/opt/agent-vps-video; fi
      rm -rf "$f"
      echo "Supprimé : $f"
    done
    for nom in "${skills3d[@]}"; do
      c rm -rf "${SKILLS:?}/$nom"
      echo "Skill supprimée : $nom"
    done
    if (( xvfb )); then apt-get purge -y xvfb; fi
    echo "Les dossiers de travail des anciennes vidéos (/home/codeur/rendus/<n°>) sont gardés."
  fi
fi

titre "2. Paquets et configuration"
apt-get install -y --no-install-recommends ffmpeg jq time
if [[ -f "$CONF" ]] && grep -q '^BLENDER_VERSION=' "$CONF"; then
  mv "$CONF" "$CONF.avant-2d"
  echo "Ancien $CONF (3D) mis de côté : $CONF.avant-2d"
fi
if [[ -f "$CONF" ]]; then
  echo "$CONF existe déjà : conservé."
else
  install -o root -g root -m 644 "$SOURCE/config/video.conf.example" "$CONF"
fi
# Réglages ajoutés depuis (voix clonée) : repris de l'exemple s'ils manquent, le reste est gardé.
for v in VOIX_MOTEUR VOIX_DIR VOIX_REFERENCE CHATTERBOX_REVISION WHISPER_REVISION; do
  if ! grep -q "^$v=" "$CONF"; then
    grep "^$v=" "$SOURCE/config/video.conf.example" >> "$CONF"
    echo "Ajouté à $CONF : $(grep "^$v=" "$CONF")"
  fi
done
# shellcheck source=/dev/null
. "$CONF"
: "${VOIX_MOTEUR:?}" "${VOIX_DIR:?}" "${VOIX_REFERENCE:?}" "${CHATTERBOX_REVISION:?}" "${WHISPER_REVISION:?}"
: "${PLAYWRIGHT_VERSION:?}" "${VIDEO_PY_DIR:?}" "${NAVIGATEURS:?}" "${RENDUS:?}" "${VIDEO_FILS:?}"
: "${VIDEO_NICE:?}" "${TELEGRAM_MAX_MO:?}"

titre "3. Python, Playwright et Chromium sans écran"
PY="$VIDEO_PY_DIR/.venv/bin/python"
[[ -x "$PY" ]] || "$UV_BIN" venv --quiet --python 3.12 "$VIDEO_PY_DIR/.venv"
"$UV_BIN" pip install --python "$PY" "playwright==$PLAYWRIGHT_VERSION"
# Bibliothèques système de Chromium (apt), puis le navigateur sans écran seul (pas de Chrome complet).
"$VIDEO_PY_DIR/.venv/bin/playwright" install-deps chromium
PLAYWRIGHT_BROWSERS_PATH="$NAVIGATEURS" "$VIDEO_PY_DIR/.venv/bin/playwright" install --only-shell chromium
chown -R root:root "$VIDEO_PY_DIR"
chmod -R a+rX,go-w "$VIDEO_PY_DIR"
# Vérifie l'import utilisé par video.py ; la version vient des métadonnées (le module n'a pas __version__).
"$PY" -c "import importlib.metadata as m, playwright.sync_api; print('Playwright', m.version('playwright'))"

titre "4. Clé Azure (voix)"
if [[ -f "$AZURE" ]]; then
  echo "$AZURE existe déjà : conservé."
else
  install -o root -g codeur -m 640 "$SOURCE/config/azure-voix.env.example" "$AZURE"
  echo "$AZURE créé (vide)."
fi
chown root:codeur "$AZURE"
chmod 640 "$AZURE"
if [[ -z "$(lire_valeur "$AZURE" AZURE_SPEECH_KEY)" || -z "$(lire_valeur "$AZURE" AZURE_SPEECH_REGION)" ]]; then
  attention "Clé Azure vide : remplis $AZURE (sudo nano $AZURE), puis relance ce script pour l'essai complet."
fi

titre "5. Skill, dossiers, droits de Claude Code"
# Skill du dépôt, écrite EN TANT QUE codeur, comme 06_skills.sh. Elle remplace celle du même nom ;
# les autres skills de codeur sont gardées.
c mkdir -p "$SKILLS"
c chmod 700 "$HOME_CODEUR/.claude"
c rm -rf "${SKILLS:?}/$SKILL"
c tar -xf - -C "$SKILLS" --no-same-owner < <(tar -C "$SOURCE/video/skills" -cf - "$SKILL")
c chmod -R u+rwX,go-rwx "$SKILLS"
echo "Skill installée : $SKILL"
[[ ! -L "$RENDUS" ]] || erreur "$RENDUS est un lien symbolique : refusé."
dossier "$RENDUS" codeur agent 2750          # un sous-dossier par tâche, lisible par l'exécuteur
dossier "$SRV_AGENT/videos" agent agent 750  # copies en attente d'envoi par le bot Contrôle
if grep -qE '^OUTILS="[^"]*Bash\(ffprobe \*\)' "$CONF_CODEUR"; then
  echo "ffmpeg et ffprobe déjà autorisés à Claude Code."
elif confirmer "Autoriser Bash(ffmpeg *) et Bash(ffprobe *) à Claude Code (contrôle des vidéos) ?"; then
  cp -p "$CONF_CODEUR" "$CONF_CODEUR.avant-video"
  sed -i 's/^OUTILS="/OUTILS="Bash(ffmpeg *),Bash(ffprobe *),/' "$CONF_CODEUR"
  echo "Ajouté (ancienne version : $CONF_CODEUR.avant-video)."
fi

titre "6. Voix clonée (facultatif)"
VPY="$VOIX_DIR/.venv/bin/python"
if confirmer "Installer ou mettre à jour la voix clonée (Chatterbox, ~6 Go de disque) ?"; then
  # Python 3.11 géré par uv (version de l'essai sur le PC), torch pour le processeur seul (sans CUDA),
  # puis les versions exactes de video/voix-clone.txt.
  [[ -x "$VPY" ]] || "$UV_BIN" venv --quiet --python 3.11 "$VOIX_DIR/.venv"
  "$UV_BIN" pip install --python "$VPY" --index-url https://download.pytorch.org/whl/cpu \
    "torch==2.6.0" "torchaudio==2.6.0"
  "$UV_BIN" pip install --python "$VPY" -r "$SOURCE/video/voix-clone.txt"
  # Modèles à une version fixée, posés une fois : la voix ne touche plus au réseau ensuite.
  HF_HUB_DISABLE_XET=1 "$VPY" - "$VOIX_DIR/modeles" "$CHATTERBOX_REVISION" "$WHISPER_REVISION" <<'PY'
import sys
from huggingface_hub import snapshot_download

dossier, chatterbox, whisper = sys.argv[1:]
snapshot_download("ResembleAI/chatterbox", revision=chatterbox, local_dir=f"{dossier}/chatterbox",
                  allow_patterns=["ve.pt", "t3_mtl23ls_v2.safetensors", "s3gen.pt", "conds.pt",
                                  "grapheme_mtl_merged_expanded_v1.json", "Cangjie5_TC.json"])
snapshot_download("Systran/faster-whisper-small", revision=whisper, local_dir=f"{dossier}/whisper-small")
PY
  chown -R root:root "$VOIX_DIR"
  chmod -R a+rX,go-w "$VOIX_DIR"
  "$VPY" -c "import importlib.metadata as m; print('chatterbox-tts', m.version('chatterbox-tts'), '— torch', m.version('torch'))"
fi
if [[ -f "$VOIX_REFERENCE" ]]; then
  chown root:codeur "$VOIX_REFERENCE"
  chmod 640 "$VOIX_REFERENCE"
  echo "Extrait de ta voix : $VOIX_REFERENCE"
elif [[ -x "$VPY" ]]; then
  attention "Extrait de ta voix absent. Depuis ton PC : scp videos/ma-voix-reference.wav <toi>@<IP>:/tmp/
     puis ici : sudo install -o root -g codeur -m 640 /tmp/ma-voix-reference.wav $VOIX_REFERENCE
     et relance ce script."
fi
if [[ -x "$VPY" && -f "$VOIX_REFERENCE" && "$VOIX_MOTEUR" != clone ]] \
   && confirmer "Utiliser ta voix clonée pour toutes les vidéos (VOIX_MOTEUR=clone dans $CONF) ?"; then
  sed -i 's/^VOIX_MOTEUR=.*/VOIX_MOTEUR="clone"/' "$CONF"
  VOIX_MOTEUR=clone
fi
echo "Voix des vidéos : $VOIX_MOTEUR"

titre "7. Essai"
# L'exemple de la skill (« Pourquoi le ciel est bleu », ~1 min 07 avec la voix), lancé en tant que codeur
# avec le même environnement que agent-codeur.
essai="$RENDUS/essai"
script="$SKILLS/$SKILL/scripts/video.py"
c rm -rf "$essai"
c mkdir -p "$essai/partie-1"
c cp "$SKILLS/$SKILL/assets/exemple/histoire.js" "$essai/partie-1/histoire.js"
# La clé Azure est lue par codeur dans le fichier (groupe codeur), jamais passée en argument (visible
# dans ps).
lancer() {
  # shellcheck disable=SC2016  # variables développées par le bash de codeur
  c env VIDEO_PY="$PY" PLAYWRIGHT_BROWSERS_PATH="$NAVIGATEURS" VIDEO_FILS="$VIDEO_FILS" bash -c \
    'set -a; . "$0"; set +a; exec /usr/bin/time -f "    durée : %e s — mémoire maximale : %M Ko" nice -n "$1" python3 "$2" "${@:3}"' \
    "$AZURE" "$VIDEO_NICE" "$script" "$@"
}
if lancer images "$essai/partie-1"; then
  c cat "$essai/partie-1/planche.jpg" > /tmp/video-essai-planche.jpg
  echo "Images de contrôle (sans voix) : /tmp/video-essai-planche.jpg"
else
  erreur "l'essai des images a échoué (message ci-dessus)."
fi
if [[ "$VOIX_MOTEUR" == clone ]]; then
  # Voix clonée : quelques minutes par phrase. Mémoire maximale mesurée (Chatterbox compris) et comparée à
  # la limite du service qui fera le rendu des vraies vidéos.
  echo "Voix clonée de l'exemple (12 phrases) : compter 15 à 40 minutes…"
  memoire="$(mktemp)"
  chown codeur "$memoire"
  debut=$SECONDS
  if c env VIDEO_PY="$PY" PLAYWRIGHT_BROWSERS_PATH="$NAVIGATEURS" VIDEO_FILS="$VIDEO_FILS" \
       VOIX_MOTEUR=clone VOIX_PY="$VPY" VOIX_MODELES="$VOIX_DIR/modeles" VOIX_REFERENCE="$VOIX_REFERENCE" \
       /usr/bin/time -f "%M" -o "$memoire" nice -n "$VIDEO_NICE" python3 "$script" voix "$essai/partie-1" \
     && lancer rendu "$essai/partie-1"; then
    c cat "$essai/partie-1/video.mp4" > /tmp/video-essai.mp4
    echo "Vidéo d'essai (ta voix) : /tmp/video-essai.mp4"
  else
    attention "L'essai de la voix clonée ou du rendu a échoué (message ci-dessus)."
  fi
  mo=$(( $(tail -n 1 "$memoire" 2>/dev/null || echo 0) / 1024 ))
  rm -f "$memoire"
  echo "Voix clonée : $(( (SECONDS - debut) / 60 )) min, mémoire maximale $mo Mo."
  limite="$(systemctl show agent-executeur -p MemoryMax --value 2>/dev/null || echo infinity)"
  if [[ "$limite" =~ ^[0-9]+$ ]] && (( mo * 1024 * 1024 + 1024 * 1024 * 1024 > limite )); then
    attention "Moins de 1 Go de marge sous MemoryMax de agent-executeur ($(( limite / 1024 / 1024 )) Mo) : le
     rendu des vidéos risque d'être tué. Vérifie la mémoire libre (free -h, trading et Ollama compris),
     puis relève la limite : sudo systemctl edit agent-executeur  ([Service] MemoryMax=…)."
  fi
elif [[ -n "$(lire_valeur "$AZURE" AZURE_SPEECH_KEY)" ]]; then
  if lancer voix "$essai/partie-1" && lancer rendu "$essai/partie-1"; then
    c cat "$essai/partie-1/video.mp4" > /tmp/video-essai.mp4
    echo "Vidéo d'essai : /tmp/video-essai.mp4"
  else
    attention "L'essai de la voix ou du rendu a échoué (message ci-dessus)."
  fi
else
  echo "Clé Azure vide et voix clonée non choisie : voix et vidéo d'essai sautées."
fi

titre "Suite"
cat <<EOF
  1. Si ce n'est pas fait, active la section video de /etc/agent-vps/config.yaml :
       video:
         projets: [videos]
         rendus: $RENDUS
         envois: $SRV_AGENT/videos
         duree_max_rendu_min: 300   # voix clonée : plusieurs minutes par phrase
         parties_max: 5
         max_tours: 60
         duree_max_min: 120
     puis : sudo systemctl restart agent-executeur agent-controle
  2. Dans le bot Contrôle : /video (thème libre) ou /video <thème>.
  3. Pour regarder l'essai sur ton PC : scp <toi>@<IP>:/tmp/video-essai.mp4 .
EOF
