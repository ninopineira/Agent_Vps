"""Lancement des étapes côté `codeur`, via `sudo -n -u codeur /usr/local/lib/agent-vps/agent-codeur`.

La règle sudoers n'autorise QUE ce script (propriété de root). Il valide ses arguments, travaille
dans /home/codeur/projets/<projet> et lance Claude Code avec la liste d'outils fixée par root.
"""

from __future__ import annotations

import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol


@dataclass
class Resultat:
    code: int
    stdout: str
    stderr: str
    interruption: Literal["annulation", "delai"] | None = None


class Lanceur(Protocol):
    def preparer(self, projet: str, base: str, branche: str) -> None: ...

    def executer(
        self,
        projet: str,
        consigne: Path,
        max_tours: int,
        modele: str,
        arreter: Callable[[], bool],
        delai_s: float,
    ) -> Resultat: ...

    def finaliser(self, projet: str, message: Path) -> None: ...

    def rendre(self, tache: int, arreter: Callable[[], bool], delai_s: float) -> Resultat: ...


class ErreurLanceur(RuntimeError):
    pass


class LanceurSudo:
    def __init__(self, script: Path, utilisateur: str = "codeur", attente_s: float = 2.0) -> None:
        self.script, self.utilisateur, self.attente_s = Path(script), utilisateur, attente_s

    def _commande(self, *args: str) -> list[str]:
        return ["sudo", "-n", "-u", self.utilisateur, str(self.script), *args]

    def _simple(self, *args: str) -> None:
        r = subprocess.run(
            self._commande(*args), capture_output=True, text=True, timeout=900, check=False
        )
        if r.returncode != 0:
            raise ErreurLanceur(f"{args[0]} : {(r.stderr or r.stdout).strip()[-800:]}")

    def preparer(self, projet: str, base: str, branche: str) -> None:
        self._simple("preparer", projet, base, branche)

    def finaliser(self, projet: str, message: Path) -> None:
        self._simple("finaliser", projet, str(message))

    def executer(
        self,
        projet: str,
        consigne: Path,
        max_tours: int,
        modele: str,
        arreter: Callable[[], bool],
        delai_s: float,
    ) -> Resultat:
        """Lance Claude Code ; surveille l'annulation et la durée maximale (SIGTERM relayé par sudo)."""
        args = ["executer", projet, str(consigne), str(max_tours)] + ([modele] if modele else [])
        return self._surveiller(args, arreter, delai_s)

    def rendre(self, tache: int, arreter: Callable[[], bool], delai_s: float) -> Resultat:
        """Rendu final de la vidéo préparée par Claude Code (sans Claude), surveillé de la même façon."""
        return self._surveiller(["rendre", str(tache)], arreter, delai_s)

    def _surveiller(self, args: list[str], arreter: Callable[[], bool], delai_s: float) -> Resultat:
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            proc = subprocess.Popen(self._commande(*args), stdout=out, stderr=err)
            debut, interruption = time.monotonic(), None
            while proc.poll() is None:
                if arreter():
                    interruption = "annulation"
                elif time.monotonic() - debut > delai_s:
                    interruption = "delai"
                if interruption:
                    proc.terminate()  # sudo relaie le signal à Claude Code
                    try:
                        proc.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
                    break
                time.sleep(self.attente_s)
            out.seek(0)
            err.seek(0)
            return Resultat(
                proc.returncode if proc.returncode is not None else -1,
                out.read().decode("utf-8", "replace"),
                err.read().decode("utf-8", "replace"),
                interruption,  # type: ignore[arg-type]
            )
