"""Compteur mensuel des dépenses (mois calendaire UTC, comme la facturation) et état du proxy."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any, Literal

from ..config import Budget
from ..db import Horloge, iso, utcnow

Mode = Literal["api", "local"]


def mois(dt: datetime) -> str:
    return dt.strftime("%Y-%m")


class Compteur:
    def __init__(self, conn: sqlite3.Connection, budget: Budget, horloge: Horloge = utcnow) -> None:
        self.conn, self.budget, self.horloge = conn, budget, horloge

    # ------------------------------------------------------------------ écriture
    def enregistrer(
        self,
        mode: Mode,
        modele: str | None,
        comptes: dict[str, int],
        cout: float,
        statut_http: int | None,
    ) -> None:
        maintenant = self.horloge()
        self.conn.execute(
            "INSERT INTO appels (ts,mois,mode,modele,entree,sortie,cache_ecriture,cache_lecture,cout_usd,statut_http) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                iso(maintenant),
                mois(maintenant),
                mode,
                modele,
                comptes.get("entree", 0),
                comptes.get("sortie", 0),
                comptes.get("cache_ecriture", 0),
                comptes.get("cache_lecture", 0),
                cout,
                statut_http,
            ),
        )

    def _ecrire_etat(self, cle: str, valeur: str) -> None:
        self.conn.execute(
            "INSERT INTO etat (cle, valeur) VALUES (?, ?) ON CONFLICT(cle) DO UPDATE SET valeur=excluded.valeur",
            (cle, valeur),
        )

    def _lire_etat(self, cle: str) -> str | None:
        row = self.conn.execute("SELECT valeur FROM etat WHERE cle=?", (cle,)).fetchone()
        return row[0] if row else None

    def forcer_local(self, actif: bool) -> None:
        """Commande /local du bot Contrôle. Désactiver lève aussi un « crédit épuisé » du mois."""
        self._ecrire_etat("force_local", "1" if actif else "0")
        if not actif:
            self._ecrire_etat("epuise", "")

    def marquer_epuise(self) -> None:
        """Anthropic a refusé pour crédit insuffisant : local jusqu'à la fin du mois."""
        self._ecrire_etat("epuise", mois(self.horloge()))

    # ------------------------------------------------------------------ lecture
    def depense_usd(self) -> float:
        row = self.conn.execute(
            "SELECT COALESCE(SUM(cout_usd), 0) FROM appels WHERE mois=? AND mode='api'",
            (mois(self.horloge()),),
        ).fetchone()
        return float(row[0])

    def mode(self) -> tuple[Mode, str]:
        """(mode, raison) pour la prochaine requête."""
        if self._lire_etat("force_local") == "1":
            return "local", "mode local forcé (/local on)"
        if self._lire_etat("epuise") == mois(self.horloge()):
            return "local", "crédit Anthropic épuisé ce mois-ci"
        if self.depense_usd() * self.budget.eur_par_usd >= self.budget.plafond_eur:
            return "local", f"plafond de {self.budget.plafond_eur:g} € atteint"
        return "api", "budget disponible"

    def etat(self) -> dict[str, Any]:
        m = mois(self.horloge())
        depense = self.depense_usd()
        depense_eur = depense * self.budget.eur_par_usd
        mode, raison = self.mode()
        lignes = self.conn.execute(
            "SELECT mode, COUNT(*) FROM appels WHERE mois=? GROUP BY mode", (m,)
        ).fetchall()
        compte = {r[0]: r[1] for r in lignes}
        return {
            "mois": m,
            "depense_usd": round(depense, 4),
            "depense_eur": round(depense_eur, 4),
            "plafond_eur": self.budget.plafond_eur,
            "restant_eur": round(max(0.0, self.budget.plafond_eur - depense_eur), 4),
            "part": round(depense_eur / self.budget.plafond_eur, 4)
            if self.budget.plafond_eur
            else 1.0,
            "mode": mode,
            "raison": raison,
            "requetes_api": compte.get("api", 0),
            "requetes_locales": compte.get("local", 0),
        }
