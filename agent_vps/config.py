"""Configuration typée (YAML → pydantic). Aucun secret ici : les secrets arrivent par l'environnement."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

CHEMIN_DEFAUT = "/etc/agent-vps/config.yaml"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Chemins(_Strict):
    base_agent: Path
    base_budget: Path
    miroirs: Path
    consignes: Path
    projets_codeur: Path
    lanceur_codeur: Path


class Tarif(_Strict):
    """Dollars par million de tokens."""

    entree: float = Field(ge=0)
    sortie: float = Field(ge=0)
    cache_lecture: float = Field(ge=0)
    seuil_long: int | None = None
    entree_long: float | None = None
    sortie_long: float | None = None


class Local(_Strict):
    url: str
    modele: str


class Budget(_Strict):
    hote: str = "127.0.0.1"
    port: int = 9200
    plafond_eur: float = Field(ge=0)
    eur_par_usd: float = Field(gt=0)
    seuils_alerte: list[float] = [0.5, 0.8, 1.0]
    repli_sur_erreur: bool = True
    anthropic_url: str = "https://api.anthropic.com"
    anthropic_version: str = "2023-06-01"
    timeout_s: float = 300
    local: Local
    tarifs: dict[str, Tarif]


class MCP(_Strict):
    hote: str = "127.0.0.1"
    port: int = 9102
    propositions_max_heure: int = Field(ge=1)
    taille_max_sortie: int = Field(ge=1000)


class Taches(_Strict):
    expiration_proposition_min: int = Field(ge=1)
    max_tours_defaut: int = Field(ge=1)
    max_tours_max: int = Field(ge=1)
    duree_max_min: int = Field(ge=1)
    executions_max_jour: int = Field(ge=1)
    consigne_max_caracteres: int = Field(ge=100)
    branche_prefixe: str = "hermes"
    intervalle_s: float = 5


class ClaudeCode(_Strict):
    modele: str = ""


class GitHub(_Strict):
    active: bool = True
    proprietaire: str = ""
    type_proprietaire: Literal["user", "org"] = "user"
    creer_depots: bool = True
    api: str = "https://api.github.com"


class Controle(_Strict):
    intervalle_s: float = 10
    intervalle_budget_s: float = 300
    fuseau_affichage: str = "Europe/Paris"
    # Caractères affichés dans Telegram (un message fait au plus 4 096 caractères, en-tête compris).
    limite_consigne: int = Field(default=3000, ge=200, le=3500)
    limite_resume: int = Field(default=3500, ge=200, le=3500)


CHEMIN_RELATIF = r"^[A-Za-z0-9_-][A-Za-z0-9._-]*(/[A-Za-z0-9_-][A-Za-z0-9._-]*)*$"  # sans « .. »


class Publication(_Strict):
    """Mise en ligne automatique d'un dossier du dépôt après chaque tâche (fichiers statiques)."""

    source: str = Field(pattern=CHEMIN_RELATIF)
    cible: Path  # dossier servi par le serveur web, propriété d'agent, droits 755


class PublicationAuto(_Strict):
    """Mise en ligne de tout projet dont la branche contient `source`, dans `racine/<projet>`."""

    racine: Path  # propriété d'agent, servie par le serveur web sous /<projet>/
    source: str = Field(default="public", pattern=CHEMIN_RELATIF)
    url: str = ""  # adresse du site, pour annoncer le lien (ex. https://exemple.sslip.io)


class Video(_Strict):
    """Projets vidéo : après Claude Code, rendu final (agent-codeur rendre) puis envoi par le bot Contrôle."""

    projets: list[str] = Field(min_length=1)
    rendus: Path = Path(
        "/home/codeur/rendus"
    )  # dossiers de travail <n° de tâche>/ (codeur:agent 2750)
    envois: Path = Path("/srv/agent/videos")  # vidéos en attente d'envoi Telegram (agent)
    duree_max_rendu_min: int = Field(default=120, ge=1)  # rendu de toutes les parties
    parties_max: int = Field(default=5, ge=1, le=9)  # vidéos d'une même série (une tâche)
    max_tours: int = Field(default=60, ge=1)  # tours de Claude Code pour /video
    duree_max_min: int = Field(default=120, ge=1)  # Claude Code sur un projet vidéo
    # Voix Azure imposées par /video, à tour de rôle (une vidéo sur deux en voix féminine).
    voix: list[
        Annotated[str, StringConstraints(pattern=r"^[a-z]{2}-[A-Z]{2}-[A-Za-z]+Neural$")]
    ] = Field(
        default=[
            "fr-FR-HenriNeural",
            "fr-FR-VivienneMultilingualNeural",
            "fr-FR-LucienMultilingualNeural",
            "fr-FR-DeniseNeural",
            "fr-FR-JeromeNeural",
            "fr-FR-JosephineNeural",
            "fr-FR-RemyMultilingualNeural",
            "fr-FR-CoralieNeural",
        ],
        min_length=1,
    )


class Settings(_Strict):
    chemins: Chemins
    budget: Budget
    mcp: MCP
    taches: Taches
    claude_code: ClaudeCode
    github: GitHub
    controle: Controle
    publication: dict[str, Publication] = {}  # clé : nom du projet ; l'emporte sur publication_auto
    publication_auto: PublicationAuto | None = None
    video: Video | None = None


def depuis_dict(data: dict[str, Any]) -> Settings:
    return Settings.model_validate(data)


def charger(chemin: str | Path | None = None) -> Settings:
    """Lit la configuration (AGENT_CONFIG, sinon /etc/agent-vps/config.yaml)."""
    p = Path(chemin or os.environ.get("AGENT_CONFIG", CHEMIN_DEFAUT))
    with p.open(encoding="utf-8") as f:
        return depuis_dict(yaml.safe_load(f))


def secret(nom: str) -> str:
    """Secret obligatoire lu dans l'environnement (fichier EnvironmentFile de systemd)."""
    valeur = os.environ.get(nom, "").strip()
    if not valeur:
        raise SystemExit(f"variable d'environnement manquante : {nom}")
    return valeur
