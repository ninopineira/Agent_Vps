"""Coût d'un appel à partir de l'objet `usage` renvoyé par la Messages API."""

from __future__ import annotations

from typing import Any

from ..config import Tarif

ECRITURE_CACHE_5MIN = 1.25  # multiplicateur du prix d'entrée
ECRITURE_CACHE_1H = 2.0


def _entier(usage: dict[str, Any], cle: str) -> int:
    v = usage.get(cle)
    return int(v) if isinstance(v, int | float) else 0


def tokens(usage: dict[str, Any]) -> dict[str, int]:
    """Comptes normalisés : entree, sortie, cache_ecriture (5 min + 1 h), cache_lecture."""
    detail = usage.get("cache_creation") or {}
    ecriture_1h = _entier(detail, "ephemeral_1h_input_tokens") if isinstance(detail, dict) else 0
    return {
        "entree": _entier(usage, "input_tokens"),
        "sortie": _entier(usage, "output_tokens"),
        "cache_ecriture": _entier(usage, "cache_creation_input_tokens"),
        "cache_ecriture_1h": ecriture_1h,
        "cache_lecture": _entier(usage, "cache_read_input_tokens"),
    }


def cout_usd(tarif: Tarif, usage: dict[str, Any]) -> float:
    """Dollars dépensés pour un appel. Au-delà de `seuil_long` tokens de prompt : tarifs longs."""
    t = tokens(usage)
    prompt = t["entree"] + t["cache_ecriture"] + t["cache_lecture"]
    long = tarif.seuil_long is not None and prompt > tarif.seuil_long
    p_in = tarif.entree_long if long and tarif.entree_long is not None else tarif.entree
    p_out = tarif.sortie_long if long and tarif.sortie_long is not None else tarif.sortie
    p_lecture = tarif.cache_lecture * (p_in / tarif.entree) if tarif.entree else tarif.cache_lecture
    ecriture_1h = min(t["cache_ecriture_1h"], t["cache_ecriture"])
    ecriture_5min = t["cache_ecriture"] - ecriture_1h
    total = (
        t["entree"] * p_in
        + ecriture_5min * p_in * ECRITURE_CACHE_5MIN
        + ecriture_1h * p_in * ECRITURE_CACHE_1H
        + t["cache_lecture"] * p_lecture
        + t["sortie"] * p_out
    )
    return total / 1_000_000
