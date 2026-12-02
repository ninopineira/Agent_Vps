"""Dépôts miroirs (utilisateur agent) : seul pont entre GitHub et les copies de travail de Claude Code.

    GitHub ⇄ (jeton, utilisateur agent) miroir nu /srv/agent/miroirs/<projet>.git
                                          ⇅ (lecture locale, sans jeton)
                         copie de travail /home/codeur/projets/<projet> (utilisateur codeur)

Le jeton GitHub ne quitte jamais l'utilisateur agent : il passe par des variables d'environnement
GIT_CONFIG_* (jamais dans les arguments, visibles par `ps`). Agent ne lance aucune commande git
DANS la copie de travail de codeur : il ne fait que la lire (fetch), ce qui n'exécute pas ses hooks.
"""

from __future__ import annotations

import base64
import os
import subprocess
from collections.abc import Callable
from pathlib import Path

from .modeles import branche_valide


class ErreurGit(RuntimeError):
    pass


def url_github(depot: str) -> str:
    return f"https://github.com/{depot}.git"


def env_jeton_github(jeton: str) -> dict[str, str]:
    """En-tête d'authentification pour github.com, transmis par l'environnement de git."""
    b64 = base64.b64encode(f"x-access-token:{jeton}".encode()).decode()
    return {
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
        "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {b64}",
    }


class Miroirs:
    def __init__(
        self,
        racine: Path,
        projets_codeur: Path,
        url_depot: Callable[[str], str] = url_github,
        env_auth: dict[str, str] | None = None,
    ) -> None:
        self.racine, self.projets_codeur = Path(racine), Path(projets_codeur)
        self.url_depot, self.env_auth = url_depot, env_auth or {}

    def chemin(self, projet: str) -> Path:
        return self.racine / f"{projet}.git"

    def _git(self, *args: str, auth: bool = False, timeout: int = 900) -> str:
        env = {
            **{k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")},
            "GIT_TERMINAL_PROMPT": "0",
            **(self.env_auth if auth else {}),
        }
        r = subprocess.run(
            ["git", *args], capture_output=True, text=True, env=env, timeout=timeout, check=False
        )
        if r.returncode != 0:
            # Le message de git ne contient pas le jeton (il n'est ni dans l'URL ni dans les arguments).
            raise ErreurGit(f"git {args[0] if args else ''} : {r.stderr.strip()[-500:]}")
        return r.stdout

    def assurer(self, projet: str) -> Path:
        m = self.chemin(projet)
        if not (m / "HEAD").exists():
            m.mkdir(parents=True, exist_ok=True)
            self._git("init", "--bare", "--quiet", str(m))
        return m

    def synchroniser(self, projet: str, depot: str) -> None:
        """Met le miroir à jour depuis GitHub (toutes les branches)."""
        m = self.assurer(projet)
        self._git(
            "-C", str(m), "fetch", "--prune", "--no-tags", "--quiet",
            self.url_depot(depot), "+refs/heads/*:refs/heads/*",
            auth=True,
        )  # fmt: skip

    def branches(self, projet: str) -> list[str]:
        sortie = self._git(
            "-C",
            str(self.assurer(projet)),
            "for-each-ref",
            "--format=%(refname:short)",
            "refs/heads",
        )
        return [b for b in sortie.split() if b]

    def a_branche(self, projet: str, branche: str) -> bool:
        return branche in self.branches(projet)

    def recuperer(self, projet: str, branches: list[str]) -> None:
        """Lit les branches produites dans la copie de travail de codeur (lecture seule)."""
        for b in branches:
            if not branche_valide(b):
                raise ErreurGit(f"branche refusée : {b}")
        source = self.projets_codeur / projet
        refspecs = [f"+refs/heads/{b}:refs/heads/{b}" for b in branches]
        self._git(
            "-c", "safe.directory=*", "-c", "protocol.file.allow=always",
            "-C", str(self.chemin(projet)), "fetch", "--no-tags", "--quiet", str(source), *refspecs,
        )  # fmt: skip

    def pousser(self, projet: str, depot: str, branches: list[str]) -> None:
        refspecs = [f"refs/heads/{b}:refs/heads/{b}" for b in branches]
        self._git(
            "-C",
            str(self.chemin(projet)),
            "push",
            "--quiet",
            self.url_depot(depot),
            *refspecs,
            auth=True,
        )

    def contient(self, projet: str, branche: str, chemin: str) -> bool:
        """Vrai si `chemin` existe (commité) sur la branche du miroir."""
        try:
            self._git(
                "-C", str(self.chemin(projet)), "cat-file", "-e", f"refs/heads/{branche}:{chemin}"
            )
        except ErreurGit:
            return False
        return True

    def archive(self, projet: str, branche: str, chemin: str) -> bytes:
        """Archive tar d'un dossier d'une branche du miroir (contenu commité uniquement)."""
        if not branche_valide(branche):
            raise ErreurGit(f"branche refusée : {branche}")
        r = subprocess.run(
            ["git", "-C", str(self.chemin(projet)), "archive", "--format=tar",
             f"refs/heads/{branche}", "--", chemin],
            capture_output=True, timeout=300, check=False,
        )  # fmt: skip
        if r.returncode != 0:
            erreur = r.stderr.decode("utf-8", "replace").strip()[-500:]
            raise ErreurGit(f"git archive : {erreur}")
        return r.stdout

    def nb_commits(self, projet: str, base: str | None, branche: str) -> int:
        plage = f"{base}..{branche}" if base else branche
        return int(
            self._git("-C", str(self.chemin(projet)), "rev-list", "--count", plage).strip() or 0
        )

    def diffstat(self, projet: str, base: str | None, branche: str) -> str:
        if not base:
            return ""
        return self._git(
            "-C", str(self.chemin(projet)), "diff", "--shortstat", f"{base}...{branche}"
        ).strip()
