from __future__ import annotations

import socket
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from agent_vps import db
from agent_vps.config import Settings, depuis_dict

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def pas_de_reseau(monkeypatch):
    """Aucun test ne fait d'appel réseau réel : seule la boucle locale est permise."""
    connect_origine = socket.socket.connect

    def connect_local(self, adresse, *a, **k):
        hote = adresse[0] if isinstance(adresse, tuple) else adresse
        if hote not in ("127.0.0.1", "::1", "localhost"):
            raise RuntimeError("appel réseau interdit dans les tests")
        return connect_origine(self, adresse, *a, **k)

    monkeypatch.setattr(socket.socket, "connect", connect_local)


class Horloge:
    def __init__(self, dt: datetime) -> None:
        self.dt = dt

    def __call__(self) -> datetime:
        return self.dt


@pytest.fixture
def horloge() -> Horloge:
    return Horloge(datetime(2026, 12, 1, 10, 0, tzinfo=UTC))


def settings_de_test(tmp_path: Path, **surcharges) -> Settings:
    data = yaml.safe_load((RACINE / "config" / "config.example.yaml").read_text(encoding="utf-8"))
    data["chemins"] = {
        "base_agent": str(tmp_path / "agent.db"),
        "base_budget": str(tmp_path / "budget.db"),
        "miroirs": str(tmp_path / "miroirs"),
        "consignes": str(tmp_path / "consignes"),
        "projets_codeur": str(tmp_path / "projets"),
        "lanceur_codeur": str(tmp_path / "agent-codeur"),
    }
    data["github"]["proprietaire"] = "lonio"
    for cle, valeur in surcharges.items():
        data[cle] = {**(data.get(cle) or {}), **valeur}
    return depuis_dict(data)


@pytest.fixture
def settings(tmp_path) -> Settings:
    return settings_de_test(tmp_path)


@pytest.fixture
def conn(settings):
    c = db.connecter(settings.chemins.base_agent, db.SCHEMA_AGENT)
    yield c
    c.close()
