"""Accès SQLite (mode WAL) et horodatage UTC. Toutes les bases passent par ce module."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

Horloge = Callable[[], datetime]

SCHEMA_AGENT = """
CREATE TABLE IF NOT EXISTS taches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cree_le TEXT NOT NULL,
    origine TEXT NOT NULL DEFAULT 'hermes',
    projet TEXT NOT NULL,
    titre TEXT NOT NULL,
    consigne TEXT NOT NULL,
    depot_github TEXT,
    nouveau INTEGER NOT NULL DEFAULT 0,
    branche_base TEXT,
    max_tours INTEGER NOT NULL,
    statut TEXT NOT NULL,
    statut_notifie TEXT,
    nonce TEXT NOT NULL,
    message_id INTEGER,
    confirme_le TEXT,
    debut TEXT,
    fin TEXT,
    branche TEXT,
    pr_url TEXT,
    nb_commits INTEGER,
    diffstat TEXT,
    resume TEXT,
    tours INTEGER,
    cout_equivalent_usd REAL,
    erreur TEXT,
    video TEXT
);
CREATE INDEX IF NOT EXISTS taches_statut ON taches(statut);
CREATE TABLE IF NOT EXISTS projets (
    nom TEXT PRIMARY KEY,
    depot_github TEXT,
    branche_base TEXT NOT NULL,
    cree_le TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    source TEXT NOT NULL,
    action TEXT NOT NULL,
    ok INTEGER NOT NULL,
    details TEXT
);
CREATE TABLE IF NOT EXISTS alertes (cle TEXT PRIMARY KEY, ts TEXT NOT NULL);
"""
# Colonnes ajoutées après la première installation : créées dans les bases existantes.
COLONNES_AJOUTEES = {"taches": {"video": "TEXT"}}  # vidéo à envoyer par le bot Contrôle

SCHEMA_BUDGET = """
CREATE TABLE IF NOT EXISTS appels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    mois TEXT NOT NULL,
    mode TEXT NOT NULL,
    modele TEXT,
    entree INTEGER NOT NULL DEFAULT 0,
    sortie INTEGER NOT NULL DEFAULT 0,
    cache_ecriture INTEGER NOT NULL DEFAULT 0,
    cache_lecture INTEGER NOT NULL DEFAULT 0,
    cout_usd REAL NOT NULL DEFAULT 0,
    statut_http INTEGER
);
CREATE INDEX IF NOT EXISTS appels_mois ON appels(mois);
CREATE TABLE IF NOT EXISTS etat (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);
"""


def utcnow() -> datetime:
    return datetime.now(UTC)


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat(timespec="seconds")


def parse(s: str) -> datetime:
    dt = datetime.fromisoformat(s)
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def connecter(chemin: str | Path, schema: str) -> sqlite3.Connection:
    """Connexion WAL, lignes accessibles par nom, schéma créé si besoin."""
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(chemin), timeout=10, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.executescript(schema)
    _ajouter_colonnes(conn)
    return conn


def _ajouter_colonnes(conn: sqlite3.Connection) -> None:
    for table, colonnes in COLONNES_AJOUTEES.items():
        existantes = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        if not existantes:  # autre base (budget)
            continue
        for nom, type_ in colonnes.items():
            if nom not in existantes:
                try:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {nom} {type_}")
                except sqlite3.OperationalError as e:  # ajoutée au même moment par un autre service
                    if "duplicate column" not in str(e):
                        raise
