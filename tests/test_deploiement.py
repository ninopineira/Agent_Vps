"""Vérifications statiques : scripts, services, sudoers, configuration d'Hermes, séparation des secrets."""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from agent_vps.taches.mcp_serveur import OUTILS

RACINE = Path(__file__).resolve().parents[1]
SCRIPTS = [
    *sorted((RACINE / "scripts").glob("*.sh")),
    RACINE / "claude" / "agent-codeur",
]
UNITES = {p.stem: p.read_text(encoding="utf-8") for p in (RACINE / "systemd").glob("*.service")}


def lire(chemin: str) -> str:
    return (RACINE / chemin).read_text(encoding="utf-8")


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_style_des_scripts(script):
    brut = script.read_bytes()
    assert b"\r\n" not in brut, "fins de ligne LF obligatoires"
    texte = brut.decode()
    assert texte.startswith("#!/usr/bin/env bash")
    if script.name not in ("_commun.sh", "verifier.sh"):
        assert "set -euo pipefail" in texte
    if re.match(r"\d\d_|mise_a_jour", script.name):
        assert "confirmer " in texte and "exiger_root" in texte


def test_shellcheck():
    sc = shutil.which("shellcheck")
    if sc is None:
        pytest.skip("shellcheck absent (uv sync installe shellcheck-py)")
    r = subprocess.run(
        [sc, "-x", *[str(p.relative_to(RACINE)) for p in SCRIPTS]],
        cwd=RACINE,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout


def test_services_durcis():
    for nom, texte in UNITES.items():
        assert re.search(r"^User=(agent|agent-api|hermes)$", texte, re.M), nom
        assert "ProtectSystem=strict" in texte, nom
        if (
            nom != "agent-executeur"
        ):  # sudo (setuid) est nécessaire à l'exécuteur, voir le commentaire de l'unité
            assert "NoNewPrivileges=yes" in texte, nom
    assert "IPAddressAllow=localhost" in UNITES["agent-mcp"]


def test_isolation_des_services():
    hermes = UNITES["hermes-gateway"]
    for chemin in (
        "/srv/agent",
        "/srv/agent-api",
        "/etc/agent-vps",
        "/home/codeur",
        "/srv/trading",
        "/etc/trading",
    ):
        assert f"-{chemin}" in hermes, chemin
    ex = UNITES["agent-executeur"]
    for chemin in ("/srv/agent-api", "/home/hermes", "/srv/trading", "/etc/trading"):
        assert f"-{chemin}" in ex, chemin
    assert "budget.env" in UNITES["agent-budget"] and "budget.env" not in "".join(
        t for n, t in UNITES.items() if n != "agent-budget"
    ), "seul le proxy lit la clé API Claude"


def test_sudoers_une_seule_regle():
    regles = [
        ligne
        for ligne in lire("claude/sudoers-agent-vps").splitlines()
        if ligne.strip() and not ligne.startswith("#")
    ]
    assert regles == ["agent ALL=(codeur) NOPASSWD: /usr/local/lib/agent-vps/agent-codeur"]


def test_lanceur_codeur():
    texte = lire("claude/agent-codeur")
    assert (
        "unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN ANTHROPIC_BASE_URL GITHUB_TOKEN GH_TOKEN"
        in texte
    )
    assert "--permission-mode dontAsk" in texte and "--strict-mcp-config" in texte
    assert "dangerously" not in texte and "bypassPermissions" not in texte and "--bare" not in texte
    conf = lire("claude/codeur.conf.example")
    interdits = conf.split("OUTILS_INTERDITS=")[1]
    for motif in ("git push", "git remote", "git config", "sudo", "curl"):
        assert f"Bash({motif} *)" in interdits
    autorises = conf.split("OUTILS=")[1].split("OUTILS_INTERDITS=")[0]
    assert not re.search(r"[\",]Bash[,\"]", autorises), "jamais de Bash sans restriction"
    assert re.search(r"[\",]Skill,", autorises), (
        "Skill autorisé, sinon les skills sont inutilisables"
    )


def test_skills_et_plugins():
    """Marketplace locale root seule ; allowed-tools et hooks neutralisés ; jamais root chez codeur."""
    reglages = json.loads(lire("claude/managed-settings.json"))
    script = lire("scripts/06_skills.sh")
    marche = re.search(r'^MARCHE="([^"]+)"', script, re.M).group(1)
    assert reglages["strictKnownMarketplaces"] == [{"source": "directory", "path": marche}]
    assert marche.startswith("/usr/local/"), "catalogue hors de portée de codeur"
    for attendu in (
        "s/^allowed-tools:/x-allowed-tools-retire-agent-vps:/",
        "del(.hooks)",
        '/plugins/$nom/hooks"',
        "! -type f ! -type d",  # liens et fichiers spéciaux refusés
        'chown -R root:root "$MARCHE"',
    ):
        assert attendu in script, attendu
    racine = [ligne for ligne in script.splitlines() if not ligne.lstrip().startswith("c ")]
    assert not [
        ligne
        for ligne in racine
        if re.match(r"\s*(rm|mv|cp|tar|chmod|chown|mkdir|sed)\b.*\$(SKILLS|HOME_CODEUR)", ligne)
    ], "jamais de commande root dans le dossier de codeur"
    deploiement = lire("pc/deploiement.ps1")
    for option in ("-TousLesSkills", "-TousLesPlugins", "/XJ", "agent-vps-extensions.tgz"):
        assert option in deploiement, option


def test_configuration_hermes():
    cfg = yaml.safe_load(lire("hermes/config.yaml"))
    assert cfg["model"]["provider"] == "custom:budget"
    assert cfg["providers"]["budget"]["api"].startswith("http://127.0.0.1:")
    assert cfg["providers"]["budget"]["transport"] == "anthropic_messages"
    assert set(cfg["mcp_servers"]) == {"code"}  # trading est commenté par défaut
    code = cfg["mcp_servers"]["code"]
    assert code["url"].startswith("http://127.0.0.1:") and set(code["tools"]["include"]) == set(
        OUTILS
    )
    assert cfg["terminal"]["backend"] == "docker" and cfg["approvals"]["mode"] == "manual"
    assert cfg["cron"]["allow_agent_scheduling"] is False
    # Vocaux transcrits sur le VPS : l'audio ne part chez aucun fournisseur en ligne
    assert cfg["stt"]["enabled"] is True and cfg["stt"]["provider"] == "local"
    assert "ANTHROPIC_API_KEY" not in lire("hermes/env.example")


@pytest.mark.parametrize(
    "fichier",
    [
        "config/budget.env.example",
        "config/agent.env.example",
        "hermes/env.example",
        "claude/claude.env.example",
        "config/azure-voix.env.example",
    ],
)
def test_exemples_de_secrets_vides(fichier):
    for ligne in lire(fichier).splitlines():
        if ligne and not ligne.startswith("#"):
            assert re.fullmatch(r"[A-Z_]+=", ligne), ligne


def test_aucun_secret_dans_le_depot():
    motifs = re.compile(
        r"sk-ant-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\d{8,10}:[A-Za-z0-9_-]{30,}"
    )
    for p in RACINE.rglob("*"):
        if p.is_file() and not {
            ".venv",
            ".git",
            "__pycache__",
            ".pytest_cache",
            ".ruff_cache",
            "videos",  # photos, voix et vidéos de l'utilisateur, ignorées par git (métadonnées C2PA)
        } & set(p.parts):
            if p.suffix in (".db", ".lock"):
                continue
            assert not motifs.search(p.read_text(encoding="utf-8", errors="ignore")), p


def test_mcp_sans_acces_git_ni_github():
    """Le serveur MCP (outils d'Hermes) n'importe rien qui pousse, lance ou parle à GitHub."""
    arbre = ast.parse(lire("agent_vps/taches/mcp_serveur.py"))
    imports = {n.module or "" for n in ast.walk(arbre) if isinstance(n, ast.ImportFrom)}
    imports |= {a.name for n in ast.walk(arbre) if isinstance(n, ast.Import) for a in n.names}
    assert not {
        m
        for m in imports
        if any(x in m for x in ("gitops", "github", "lanceur", "executeur", "subprocess"))
    }
