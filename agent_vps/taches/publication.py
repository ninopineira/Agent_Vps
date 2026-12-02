"""Mise en ligne automatique (utilisateur agent) : copie un dossier commité vers le dossier du serveur web.

La source est l'archive git de la branche (lue dans le miroir), jamais la copie de travail de codeur :
seuls les fichiers ordinaires commités sont copiés. Les liens symboliques sont ignorés, si bien qu'un
lien vers un secret lisible par agent ne peut pas être publié.
"""

from __future__ import annotations

import io
import os
import tarfile
from pathlib import Path, PurePosixPath


class ErreurPublication(RuntimeError):
    pass


def _creer_dossiers(cible: Path, relatif: PurePosixPath) -> None:
    d = cible
    for partie in relatif.parts:
        d = d / partie
        if not d.is_dir():
            d.mkdir()
            os.chmod(d, 0o755)  # lisible par le serveur web malgré l'UMask 0027 du service


def installer(archive: bytes, source: str, cible: Path) -> int:
    """Remplace le contenu de `cible` par les fichiers de `source` dans l'archive. Renvoie leur nombre."""
    cible = Path(cible)
    if not cible.is_dir():
        raise ErreurPublication(f"dossier cible absent : {cible}")
    prefixe = source.rstrip("/") + "/"
    fichiers: dict[PurePosixPath, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for m in tar.getmembers():
            if not m.isfile() or not m.name.startswith(prefixe):
                continue  # dossiers, liens symboliques, fichiers hors de la source
            rel = PurePosixPath(m.name[len(prefixe) :])
            if not rel.parts or rel.is_absolute() or ".." in rel.parts:
                continue
            f = tar.extractfile(m)
            if f is not None:
                fichiers[rel] = f.read()
    if not fichiers:
        raise ErreurPublication(f"aucun fichier commité dans {source}")

    for rel, contenu in fichiers.items():
        _creer_dossiers(cible, rel.parent)
        dest = cible.joinpath(*rel.parts)
        tmp = dest.with_name(f".{dest.name}.tmp")
        tmp.write_bytes(contenu)
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)  # remplacement atomique : jamais de page à moitié écrite

    attendus = {cible.joinpath(*rel.parts) for rel in fichiers}
    for racine, dossiers, noms in os.walk(cible, topdown=False):
        for n in noms:
            p = Path(racine) / n
            if p not in attendus:
                p.unlink()
        for n in dossiers:
            p = Path(racine) / n
            if p.is_symlink():
                p.unlink()
            elif not any(p.iterdir()):
                p.rmdir()
    return len(fichiers)
