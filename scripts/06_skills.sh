#!/usr/bin/env bash
# 06 — Skills et plugins de Claude Code pour codeur, copiés depuis ton PC. Idempotent, facultatif.
# L'archive (pc/deploiement.ps1 -Skills/-Plugins/-TousLesSkills/-TousLesPlugins) contient
# skills/<nom>/ et plugins/<nom>/. Les skills et plugins synchronisés depuis claude.ai ne se chargent
# pas avec CLAUDE_CODE_OAUTH_TOKEN : la copie est le seul moyen de les avoir ici (docs/DECISIONS.md, D16).
#   - skills  → /home/codeur/.claude/skills/<nom>, écrits EN TANT QUE codeur (jamais root chez lui) ;
#   - plugins → marketplace locale $MARCHE (root, lecture seule pour codeur : Claude Code ne peut pas
#     les modifier, ils sont chargés sur place), puis « claude plugin install » pour codeur.
# Neutralisés : « allowed-tools » (accorderait des outils hors de OUTILS ; clé renommée, donc ignorée)
# et hooks des plugins (commandes lancées hors permissions). Refusés : liens, fichiers spéciaux, noms
# invalides. Un skill ou plugin déjà présent sous le même nom est remplacé ; les autres sont gardés.
# Usage : sudo bash 06_skills.sh [/tmp/agent-vps-extensions.tgz]
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
ARCHIVE="${1:-/tmp/agent-vps-extensions.tgz}"
CONF="$ETC_DIR/codeur.conf"
SKILLS="$HOME_CODEUR/.claude/skills"
MARCHE="/usr/local/share/agent-vps/plugins"     # même chemin que strictKnownMarketplaces (managed-settings.json)
NOM_MARCHE="agent-vps"
NOM_VALIDE='^[a-z0-9][a-z0-9._-]{0,63}$'
id codeur >/dev/null 2>&1 || erreur "utilisateur codeur absent : lance d'abord 01_systeme.sh."
[[ -f "$CONF" ]] || erreur "$CONF absent : lance d'abord 03_claude_code.sh."
command -v claude >/dev/null || erreur "Claude Code absent : lance d'abord 03_claude_code.sh."
command -v jq >/dev/null || erreur "jq absent : lance d'abord 01_systeme.sh."

c() { sudo -u codeur -H "$@"; }              # commande lancée en tant que codeur

titre "Ce script va :"
cat <<EOF
  1. autoriser l'outil Skill dans $CONF (si absent, après confirmation) ;
  2. vérifier l'archive $ARCHIVE et y neutraliser « allowed-tools » et les hooks ;
  3. installer ses skills dans $SKILLS ;
  4. installer ses plugins dans la marketplace locale $MARCHE, puis pour codeur.
EOF
confirmer "Continuer ?" || exit 1

titre "1. Outil Skill"
if grep -qE '^OUTILS="([^"]*,)?Skill,' "$CONF"; then
  echo "Skill déjà autorisé."
else
  attention "Skill absent de OUTILS : Claude Code verrait les skills sans pouvoir s'en servir."
  if confirmer "Ajouter Skill au début de OUTILS dans $CONF ?"; then
    cp -p "$CONF" "$CONF.avant-skills"
    sed -i 's/^OUTILS="/OUTILS="Skill,/' "$CONF"
    echo "Ajouté (ancienne version : $CONF.avant-skills)."
  fi
fi

if [[ ! -f "$ARCHIVE" ]]; then
  echo "Pas d'archive $ARCHIVE : envoie-la avec pc/deploiement.ps1 -TousLesSkills -TousLesPlugins."
  exit 0
fi

titre "2. Vérification et neutralisation"
attente="$(mktemp -d)"                       # root 700 : codeur n'y a pas accès
trap 'rm -rf "$attente"' EXIT
tar -xzf "$ARCHIVE" -C "$attente" --no-same-owner --no-same-permissions
speciaux="$(find "$attente" -mindepth 1 ! -type f ! -type d)"
[[ -z "$speciaux" ]] || erreur "liens ou fichiers spéciaux refusés dans l'archive :"$'\n'"$speciaux"
for d in "$attente"/*; do
  [[ "$(basename "$d")" =~ ^(skills|plugins)$ && -d "$d" ]] || erreur "contenu inattendu : $(basename "$d")"
done
mapfile -t skills < <(find "$attente/skills" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null | sort)
mapfile -t plugins < <(find "$attente/plugins" -mindepth 1 -maxdepth 1 -printf '%f\n' 2>/dev/null | sort)
for nom in "${skills[@]}"; do
  [[ "$nom" =~ $NOM_VALIDE ]] || erreur "nom de skill invalide : $nom"
  [[ -f "$attente/skills/$nom/SKILL.md" ]] || erreur "$nom n'est pas un skill (SKILL.md absent)."
done
for nom in "${plugins[@]}"; do
  manifeste="$attente/plugins/$nom/.claude-plugin/plugin.json"
  [[ "$nom" =~ $NOM_VALIDE ]] || erreur "nom de plugin invalide : $nom"
  [[ "$(jq -r '.name // empty' "$manifeste" 2>/dev/null)" == "$nom" ]] \
    || erreur "$nom : .claude-plugin/plugin.json absent, illisible ou d'un autre nom."
  if [[ -d "$attente/plugins/$nom/hooks" ]] || jq -e 'has("hooks")' "$manifeste" >/dev/null; then
    rm -rf "${attente:?}/plugins/$nom/hooks"
    jq 'del(.hooks)' "$manifeste" > "$manifeste.tmp" && mv "$manifeste.tmp" "$manifeste"
    echo "Hooks retirés : plugin $nom"
  fi
done
# La clé est renommée plutôt que supprimée : une liste YAML sur plusieurs lignes reste valide.
mapfile -t avec_outils < <(grep -rlE '^allowed-tools:' --include='*.md' "$attente" || true)
for f in "${avec_outils[@]}"; do
  sed -i 's/^allowed-tools:/x-allowed-tools-retire-agent-vps:/' "$f"
  echo "allowed-tools neutralisé : ${f#"$attente"/}"
done

titre "3. Skills (${#skills[@]})"
if [[ ${#skills[@]} -gt 0 ]]; then
  c mkdir -p "$SKILLS"
  c chmod 700 "$HOME_CODEUR/.claude"
  for nom in "${skills[@]}"; do
    c rm -rf "${SKILLS:?}/$nom"
    c tar -xf - -C "$SKILLS" --no-same-owner < <(tar -C "$attente/skills" -cf - "$nom")
  done
  c chmod -R u+rwX,go-rwx "$SKILLS"
  echo "Installés : ${skills[*]}"
fi

titre "4. Plugins (${#plugins[@]})"
if [[ ${#plugins[@]} -gt 0 ]]; then
  install -d -o root -g root -m 755 "$(dirname "$MARCHE")" "$MARCHE" "$MARCHE/.claude-plugin"
  for nom in "${plugins[@]}"; do
    rm -rf "${MARCHE:?}/$nom"
    cp -r "$attente/plugins/$nom" "$MARCHE/$nom"
  done
  chown -R root:root "$MARCHE"
  chmod -R u=rwX,go=rX "$MARCHE"
  # Catalogue regénéré à partir de TOUS les plugins présents (anciens envois compris).
  mapfile -t manifestes < <(find "$MARCHE" -mindepth 3 -maxdepth 3 -path '*/.claude-plugin/plugin.json' | sort)
  jq -s --arg n "$NOM_MARCHE" \
    '{name: $n, owner: {name: "agent-vps"},
      plugins: map({name, source: ("./" + .name), description: (.description // "")})}' \
    "${manifestes[@]}" > "$MARCHE/.claude-plugin/marketplace.json"
  chmod 644 "$MARCHE/.claude-plugin/marketplace.json"

  if c claude plugin marketplace list 2>/dev/null | grep -q "$NOM_MARCHE"; then
    c claude plugin marketplace update "$NOM_MARCHE"
  else
    c claude plugin marketplace add "$MARCHE"
  fi
  for nom in "${plugins[@]}"; do
    if c claude plugin install "$nom@$NOM_MARCHE" --scope user; then
      echo "Plugin installé : $nom"
    else
      attention "$nom : installation refusée (déjà installé ? vérifie avec la commande ci-dessous)."
    fi
  done
fi
rm -f "$ARCHIVE"

titre "Vérification"
cat <<EOF
  sudo -u codeur -H claude plugin list
  sudo -u codeur bash -c 'set -a; . $ETC_DIR/claude.env; cd /tmp && claude -p "Liste les skills que tu peux utiliser"'
EOF
