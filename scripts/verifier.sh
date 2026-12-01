#!/usr/bin/env bash
# Contrôle de l'installation (lecture seule) : services, proxy, MCP, modèle local, Claude Code, droits.
# Usage : sudo bash /opt/agent-vps/scripts/verifier.sh
set -uo pipefail
ICI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=scripts/_commun.sh
. "$ICI/_commun.sh"
exiger_root
ok=0; ko=0
verif() {                                    # verif "description" commande…
  local description="$1"; shift
  if "$@" >/dev/null 2>&1; then printf '  \033[32mOK\033[0m  %s\n' "$description"; ok=$((ok + 1))
  else printf '  \033[31mKO\033[0m  %s\n' "$description"; ko=$((ko + 1)); fi
}

titre "Services"
for s in agent-budget agent-mcp agent-controle agent-executeur hermes-gateway ollama; do
  verif "$s actif" systemctl is-active --quiet "$s"
done

titre "Proxy de budget (127.0.0.1:9200)"
verif "/budget répond" curl -fsS -m 5 http://127.0.0.1:9200/budget
verif "refuse une requête sans jeton" test "$(curl -s -o /dev/null -w '%{http_code}' -m 5 -X POST http://127.0.0.1:9200/v1/messages -d '{}')" = 401
curl -fsS -m 5 http://127.0.0.1:9200/budget 2>/dev/null | jq -r '"  → \(.mois) : \(.depense_eur) € / \(.plafond_eur) €, mode \(.mode) (\(.raison))"' || true

titre "Serveur MCP code (127.0.0.1:9102)"
verif "refuse une requête sans jeton" test "$(curl -s -o /dev/null -w '%{http_code}' -m 5 -X POST http://127.0.0.1:9102/mcp)" = 401
verif "n'écoute que sur la boucle locale" bash -c "! ss -ltn | grep ':9102' | grep -vq '127.0.0.1'"

titre "Modèle local"
verif "agent-local présent dans Ollama" bash -c "ollama list | grep -q '^agent-local'"

titre "Claude Code (utilisateur codeur)"
verif "claude installé" sudo -u codeur claude --version
verif "jeton d'abonnement renseigné" bash -c "grep -qE '^CLAUDE_CODE_OAUTH_TOKEN=.+' $ETC_DIR/claude.env"
verif "agent ne peut lancer que agent-codeur" bash -c "sudo -l -U agent | grep -q '$LIB_DIR/agent-codeur' && ! sudo -l -U agent | grep -q '(ALL'"
verif "codeur n'a pas sudo" bash -c "! id -nG codeur | grep -qw sudo"

titre "Secrets et droits"
for f in budget.env agent.env; do
  verif "$f en 600 root" test "$(stat -c '%a %U' "$ETC_DIR/$f")" = "600 root"
done
verif "claude.env en 640 root:codeur" test "$(stat -c '%a %U:%G' "$ETC_DIR/claude.env")" = "640 root:codeur"
verif "aucune clé API Claude chez Hermes" bash -c "! grep -qE '^ANTHROPIC_API_KEY=.+' /home/hermes/.hermes/.env"
verif "config Hermes épinglée (root)" test "$(stat -c '%U' /etc/hermes/config.yaml)" = root

echo
echo "Résultat : $ok OK, $ko KO."
[[ $ko -eq 0 ]]
