#!/usr/bin/env bash
# 02 — Modèle local de secours pour Hermes (Ollama) : utilisé quand le budget API du mois est atteint.
# Usage : sudo bash 02_modele_local.sh [modele_de_base] [contexte]
#   ex. : sudo bash 02_modele_local.sh qwen2.5:3b 65536
set -euo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root

RAM_GO=$(awk '/MemTotal/ {print int($2/1024/1024)}' /proc/meminfo)
# Hermes demande au moins 64 000 tokens de contexte pour utiliser des outils. Le cache de contexte
# coûte de la mémoire : modèle choisi selon la RAM (surcharge possible avec les arguments).
if (( RAM_GO >= 14 )); then DEFAUT_MODELE="qwen2.5:7b"; DEFAUT_CTX=65536
elif (( RAM_GO >= 7 )); then DEFAUT_MODELE="qwen2.5:3b"; DEFAUT_CTX=65536
else DEFAUT_MODELE="qwen2.5:3b"; DEFAUT_CTX=32768
fi
MODELE="${1:-$DEFAUT_MODELE}"
CTX="${2:-$DEFAUT_CTX}"
[[ "$MODELE" =~ ^[A-Za-z0-9._:/-]+$ ]] || erreur "nom de modèle invalide"
[[ "$CTX" =~ ^[0-9]+$ ]] || erreur "contexte invalide"

titre "Ce script va :"
cat <<EOF
  1. vérifier qu'Ollama est installé (le bot de trading l'utilise peut-être déjà) ;
  2. télécharger le modèle $MODELE (RAM détectée : ${RAM_GO} Go) ;
  3. créer le modèle « agent-local » avec un contexte de $CTX tokens ;
  4. tester le point d'accès compatible Anthropic d'Ollama (/v1/messages).
EOF
(( RAM_GO < 7 )) && attention "Moins de 7 Go de RAM : le mode local sera lent et limité (contexte réduit)."
confirmer "Continuer ?" || exit 1

titre "1. Ollama"
if command -v ollama >/dev/null; then
  echo "Ollama présent : $(ollama --version 2>/dev/null | tail -n1)"
else
  curl -fsSL https://ollama.com/install.sh -o /tmp/ollama-install.sh
  echo "Installateur téléchargé dans /tmp/ollama-install.sh (tu peux le lire avant)."
  confirmer "Installer Ollama ?" || exit 1
  sh /tmp/ollama-install.sh
fi
systemctl is-active --quiet ollama || systemctl start ollama

titre "2. Modèle de base"
ollama pull "$MODELE"

titre "3. Modèle agent-local"
fichier="$(mktemp)"
printf 'FROM %s\nPARAMETER num_ctx %s\n' "$MODELE" "$CTX" > "$fichier"
ollama create agent-local -f "$fichier"
rm -f "$fichier"

titre "4. Test du point d'accès /v1/messages"
reponse="$(curl -s -m 180 http://127.0.0.1:11434/v1/messages \
  -H 'content-type: application/json' -H 'anthropic-version: 2023-06-01' -H 'x-api-key: ollama' \
  -d '{"model":"agent-local","max_tokens":20,"messages":[{"role":"user","content":"Réponds uniquement : OK"}]}' || true)"
if echo "$reponse" | jq -e '.content[0].text' >/dev/null 2>&1; then
  echo "Réponse du modèle local : $(echo "$reponse" | jq -r '.content[0].text')"
else
  attention "Le point d'accès ne répond pas comme prévu : $reponse"
  attention "Mets Ollama à jour (relance l'installateur officiel) : les anciennes versions n'ont pas /v1/messages."
fi
echo "Suite : sudo bash $ICI/03_claude_code.sh"
