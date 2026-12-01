"""Validation stricte de tout ce qui vient d'Hermes (noms de projet, dépôt, branche, consigne)."""

from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

RE_PROJET = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
RE_DEPOT = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")
RE_BRANCHE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$")

# Cycle de vie d'une tâche. Aucune transition ne mène à « confirmee » hors du bot Contrôle.
STATUTS = (
    "proposee",
    "refusee",
    "expiree",
    "confirmee",
    "en_cours",
    "annulation_demandee",
    "annulee",
    "reussie",
    "echouee",
)
FINAUX = ("refusee", "expiree", "annulee", "reussie", "echouee")


class ErreurValidation(ValueError):
    pass


def branche_valide(nom: str) -> bool:
    return bool(RE_BRANCHE.match(nom)) and ".." not in nom and not nom.endswith((".lock", "/", "."))


def slug(texte: str, longueur: int = 30) -> str:
    """« Ajouter la page Contact ! » → « ajouter-la-page-contact »."""
    t = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:longueur].strip("-") or "tache"


class Proposition(BaseModel):
    """Arguments de l'outil MCP `proposer_tache`, après validation."""

    model_config = ConfigDict(extra="forbid")

    projet: str
    titre: str = Field(min_length=3, max_length=120)
    consigne: str = Field(min_length=10)
    depot_github: str | None = None
    nouveau: bool = False
    branche_base: str | None = None
    max_tours: int | None = None

    @field_validator("projet")
    @classmethod
    def _projet(cls, v: str) -> str:
        v = v.strip().lower()
        if not RE_PROJET.match(v):
            raise ValueError(
                "projet : minuscules, chiffres et tirets, 40 caractères max (ex. site-club)"
            )
        return v

    @field_validator("depot_github")
    @classmethod
    def _depot(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        v = v.strip().removeprefix("https://github.com/").removesuffix(".git")
        if not RE_DEPOT.match(v):
            raise ValueError("depot_github : format propriétaire/nom (ex. lonio/site-club)")
        return v

    @field_validator("branche_base")
    @classmethod
    def _branche(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        if not branche_valide(v.strip()):
            raise ValueError("branche_base invalide")
        return v.strip()

    @field_validator("titre")
    @classmethod
    def _titre(cls, v: str) -> str:
        return " ".join(v.split())

    @model_validator(mode="after")
    def _coherence(self) -> Proposition:
        if self.nouveau and self.depot_github:
            raise ValueError(
                "nouveau=true et depot_github sont incompatibles : choisis l'un des deux"
            )
        return self
