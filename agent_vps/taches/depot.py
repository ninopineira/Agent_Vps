"""Lecture et écriture des tâches et projets (agent.db). Les transitions sont gardées par statut."""

from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import datetime, timedelta
from typing import Any

from ..db import iso
from .modeles import Proposition


def _dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def audit(
    conn: sqlite3.Connection, ts: datetime, source: str, action: str, ok: bool, details: Any
) -> None:
    conn.execute(
        "INSERT INTO audit (ts, source, action, ok, details) VALUES (?,?,?,?,?)",
        (
            iso(ts),
            source,
            action,
            int(ok),
            json.dumps(details, ensure_ascii=False, default=str)[:4000],
        ),
    )


# ---------------------------------------------------------------------------- projets
def projet(conn: sqlite3.Connection, nom: str) -> dict[str, Any] | None:
    return _dict(conn.execute("SELECT * FROM projets WHERE nom=?", (nom,)).fetchone())


def projets(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute("SELECT * FROM projets ORDER BY nom")]


def enregistrer_projet(
    conn: sqlite3.Connection, nom: str, depot: str | None, branche_base: str, ts: datetime
) -> dict[str, Any]:
    conn.execute(
        "INSERT INTO projets (nom, depot_github, branche_base, cree_le) VALUES (?,?,?,?) "
        "ON CONFLICT(nom) DO UPDATE SET depot_github=excluded.depot_github, branche_base=excluded.branche_base",
        (nom, depot, branche_base, iso(ts)),
    )
    return projet(conn, nom)  # type: ignore[return-value]


# ---------------------------------------------------------------------------- tâches
def creer_proposition(
    conn: sqlite3.Connection, p: Proposition, max_tours: int, ts: datetime, origine: str = "hermes"
) -> dict[str, Any]:
    cur = conn.execute(
        "INSERT INTO taches (cree_le, origine, projet, titre, consigne, depot_github, nouveau, branche_base, "
        "max_tours, statut, nonce) VALUES (?,?,?,?,?,?,?,?,?, 'proposee', ?)",
        (
            iso(ts),
            origine,
            p.projet,
            p.titre,
            p.consigne,
            p.depot_github,
            int(p.nouveau),
            p.branche_base,
            max_tours,
            secrets.token_hex(8),
        ),
    )
    return tache(conn, int(cur.lastrowid))  # type: ignore[arg-type,return-value]


def tache(conn: sqlite3.Connection, id_: int) -> dict[str, Any] | None:
    return _dict(conn.execute("SELECT * FROM taches WHERE id=?", (id_,)).fetchone())


def recentes(conn: sqlite3.Connection, limite: int = 10) -> list[dict[str, Any]]:
    return [
        dict(r) for r in conn.execute("SELECT * FROM taches ORDER BY id DESC LIMIT ?", (limite,))
    ]


def transition(
    conn: sqlite3.Connection, id_: int, depuis: tuple[str, ...], vers: str, **champs: Any
) -> bool:
    """Passe la tâche à `vers` seulement si son statut actuel est dans `depuis` (atomique)."""
    sets = ", ".join(["statut=?", *[f"{k}=?" for k in champs]])
    marques = ",".join("?" * len(depuis))
    cur = conn.execute(
        f"UPDATE taches SET {sets} WHERE id=? AND statut IN ({marques})",
        (vers, *champs.values(), id_, *depuis),
    )
    return cur.rowcount == 1


def mettre_a_jour(conn: sqlite3.Connection, id_: int, **champs: Any) -> None:
    if champs:
        sets = ", ".join(f"{k}=?" for k in champs)
        conn.execute(f"UPDATE taches SET {sets} WHERE id=?", (*champs.values(), id_))


def prendre_suivante(conn: sqlite3.Connection, ts: datetime) -> dict[str, Any] | None:
    """Réserve la plus ancienne tâche confirmée (passe à en_cours) ; None s'il n'y en a pas."""
    row = conn.execute(
        "UPDATE taches SET statut='en_cours', debut=? WHERE id = ("
        "SELECT id FROM taches WHERE statut='confirmee' ORDER BY id LIMIT 1) AND statut='confirmee' "
        "RETURNING *",
        (iso(ts),),
    ).fetchone()
    return _dict(row)


def statut(conn: sqlite3.Connection, id_: int) -> str | None:
    row = conn.execute("SELECT statut FROM taches WHERE id=?", (id_,)).fetchone()
    return row[0] if row else None


def expirer(conn: sqlite3.Connection, maintenant: datetime, minutes: int) -> int:
    limite = iso(maintenant - timedelta(minutes=minutes))
    cur = conn.execute(
        "UPDATE taches SET statut='expiree', fin=? WHERE statut='proposee' AND cree_le < ?",
        (iso(maintenant), limite),
    )
    return cur.rowcount


def a_notifier(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM taches WHERE statut_notifie IS NULL OR statut_notifie != statut ORDER BY id"
        )
    ]


def marquer_notifie(
    conn: sqlite3.Connection, id_: int, statut_: str, message_id: int | None
) -> None:
    if message_id is None:
        conn.execute("UPDATE taches SET statut_notifie=? WHERE id=?", (statut_, id_))
    else:
        conn.execute(
            "UPDATE taches SET statut_notifie=?, message_id=? WHERE id=?",
            (statut_, message_id, id_),
        )


def propositions_depuis(conn: sqlite3.Connection, depuis: datetime) -> int:
    return int(
        conn.execute("SELECT COUNT(*) FROM taches WHERE cree_le >= ?", (iso(depuis),)).fetchone()[0]
    )


def executions_depuis(conn: sqlite3.Connection, depuis: datetime) -> int:
    return int(
        conn.execute(
            "SELECT COUNT(*) FROM taches WHERE debut IS NOT NULL AND debut >= ?", (iso(depuis),)
        ).fetchone()[0]
    )


def alerte_deja_envoyee(conn: sqlite3.Connection, cle: str, ts: datetime) -> bool:
    """Vrai si l'alerte `cle` a déjà été envoyée ; sinon la marque comme envoyée."""
    cur = conn.execute("INSERT OR IGNORE INTO alertes (cle, ts) VALUES (?, ?)", (cle, iso(ts)))
    return cur.rowcount == 0


def nombre_taches(conn: sqlite3.Connection, projet: str) -> int:
    """Tâches déjà créées sur un projet (rotation des voix des vidéos)."""
    return int(
        conn.execute("SELECT COUNT(*) FROM taches WHERE projet = ?", (projet,)).fetchone()[0]
    )
