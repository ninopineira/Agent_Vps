#!/usr/bin/env bash
# 08 — Vidéos 2D (skill video-2d-histoire) sur le VPS. Idempotent, facultatif.
# Retire d'abord l'ancienne chaîne 3D (Blender, MOSS-TTS-Nano, faster-whisper, banque de voix, skills
# video-3d-*), puis installe un Python avec Playwright (version épinglée) et son Chromium sans écran,
# la clé Azure (voix), la skill du dépôt pour codeur, les dossiers de travail, et fait un essai complet.
# Voir docs/DECISIONS.md, D27.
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
  6. faire un essai : images de l'exemple, puis voix et vidéo complète si la clé Azure est remplie.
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
# shellcheck source=/dev/null
. "$CONF"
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

titre "6. Essai"
# L'exemple de la skill (Gérard le grille-pain), lancé en tant que codeur avec le même environnement que
# agent-codeur. Sa dernière scène est allongée (~70 s en tout) pour dépasser 60 s, minimum du rendu.
essai="$RENDUS/essai"
script="$SKILLS/$SKILL/scripts/video.py"
c rm -rf "$essai"
c mkdir -p "$essai/partie-1"
c cp "$SKILLS/$SKILL/assets/exemple/histoire.js" "$essai/partie-1/histoire.js"
c sed -i 's/{fin: 1\.6, phrases: \[/{fin: 30, phrases: [/' "$essai/partie-1/histoire.js"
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
if [[ -n "$(lire_valeur "$AZURE" AZURE_SPEECH_KEY)" ]]; then
  if lancer voix "$essai/partie-1" && lancer rendu "$essai/partie-1"; then
    c cat "$essai/partie-1/video.mp4" > /tmp/video-essai.mp4
    echo "Vidéo d'essai : /tmp/video-essai.mp4"
  else
    attention "L'essai de la voix ou du rendu a échoué (message ci-dessus)."
  fi
else
  echo "Clé Azure vide : voix et vidéo d'essai sautées."
fi

titre "Suite"
cat <<EOF
  1. Si ce n'est pas fait, active la section video de /etc/agent-vps/config.yaml :
       video:
         projets: [videos]
         rendus: $RENDUS
         envois: $SRV_AGENT/videos
         duree_max_rendu_min: 120
         parties_max: 5
         max_tours: 60
         duree_max_min: 120
     puis : sudo systemctl restart agent-executeur agent-controle
  2. Dans le bot Contrôle : /video (thème libre) ou /video <thème>.
  3. Pour regarder l'essai sur ton PC : scp <toi>@<IP>:/tmp/video-essai.mp4 .
EOF
