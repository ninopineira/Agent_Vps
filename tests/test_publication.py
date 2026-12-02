"""Mise en ligne : seuls les fichiers ordinaires de la source sont copiés, le reste est retiré."""

from __future__ import annotations

import io
import os
import tarfile

import pytest

from agent_vps.config import Publication
from agent_vps.taches.publication import ErreurPublication, installer


def archive(fichiers: dict[str, bytes], liens: dict[str, str] | None = None) -> bytes:
    tampon = io.BytesIO()
    with tarfile.open(fileobj=tampon, mode="w") as tar:
        for nom, contenu in fichiers.items():
            info = tarfile.TarInfo(nom)
            info.size = len(contenu)
            tar.addfile(info, io.BytesIO(contenu))
        for nom, vers in (liens or {}).items():
            info = tarfile.TarInfo(nom)
            info.type, info.linkname = tarfile.SYMTYPE, vers
            tar.addfile(info)
    return tampon.getvalue()


def test_copie_et_nettoyage(tmp_path):
    cible = tmp_path / "edt"
    (cible / "vieux").mkdir(parents=True)
    (cible / "vieux" / "a.css").write_text("x", encoding="utf-8")
    a = archive(
        {
            "web/edt/index.html": b"<h1>ok</h1>",
            "web/edt/css/style.css": b"body{}",
            "web/autre.txt": b"hors source",
        },
        {"web/edt/secret.txt": "/etc/agent-vps/agent.env"},
    )
    assert installer(a, "web/edt", cible) == 2
    trouves = sorted(p.relative_to(cible).as_posix() for p in cible.rglob("*"))
    assert trouves == ["css", "css/style.css", "index.html"]  # lien ignoré, « vieux » retiré
    if os.name == "posix":
        assert (cible / "index.html").stat().st_mode & 0o777 == 0o644
        assert (cible / "css").stat().st_mode & 0o777 == 0o755


def test_erreurs(tmp_path):
    with pytest.raises(ErreurPublication, match="absent"):
        installer(archive({"web/edt/index.html": b"x"}), "web/edt", tmp_path / "absente")
    with pytest.raises(ErreurPublication, match="aucun fichier"):
        installer(archive({"web/autre.txt": b"x"}), "web/edt", tmp_path)


@pytest.mark.parametrize("source", ["../etc", "/etc", "web/../x", "web/.git", ""])
def test_source_refusee(source):
    with pytest.raises(ValueError):
        Publication(source=source, cible="/var/www/edt")
