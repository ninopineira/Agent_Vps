"""API REST de GitHub (jeton à portée fine, utilisateur agent uniquement) : dépôts privés et PR."""

from __future__ import annotations

from typing import Protocol

import httpx

from ..config import GitHub


class ErreurGitHub(RuntimeError):
    pass


class ServiceGitHub(Protocol):
    def branche_defaut(self, depot: str) -> str: ...
    def creer_depot(self, nom: str, description: str) -> str: ...
    def ouvrir_pr(self, depot: str, branche: str, base: str, titre: str, corps: str) -> str: ...


class GitHubAPI:
    def __init__(self, cfg: GitHub, jeton: str, client: httpx.Client | None = None) -> None:
        self.cfg = cfg
        self.client = client or httpx.Client(timeout=30)
        self._entetes = {
            "Authorization": f"Bearer {jeton}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "agent-vps",
        }

    def _req(self, methode: str, chemin: str, **kw) -> httpx.Response:
        r = self.client.request(methode, f"{self.cfg.api}{chemin}", headers=self._entetes, **kw)
        if r.status_code >= 400 and r.status_code != 422:
            message = (
                r.json().get("message", "")
                if r.headers.get("content-type", "").startswith("application/json")
                else ""
            )
            raise ErreurGitHub(f"GitHub {methode} {chemin} : {r.status_code} {message}".strip())
        return r

    def branche_defaut(self, depot: str) -> str:
        return str(self._req("GET", f"/repos/{depot}").json()["default_branch"])

    def creer_depot(self, nom: str, description: str) -> str:
        if not self.cfg.proprietaire:
            raise ErreurGitHub("github.proprietaire n'est pas renseigné dans config.yaml")
        chemin = (
            "/user/repos"
            if self.cfg.type_proprietaire == "user"
            else f"/orgs/{self.cfg.proprietaire}/repos"
        )
        r = self._req(
            "POST",
            chemin,
            json={
                "name": nom,
                "description": description[:300],
                "private": True,
                "auto_init": False,
            },
        )
        if r.status_code == 422:  # existe déjà : on le réutilise
            return f"{self.cfg.proprietaire}/{nom}"
        return str(r.json()["full_name"])

    def ouvrir_pr(self, depot: str, branche: str, base: str, titre: str, corps: str) -> str:
        r = self._req(
            "POST",
            f"/repos/{depot}/pulls",
            json={"title": titre[:250], "head": branche, "base": base, "body": corps[:60000]},
        )
        if r.status_code == 422:  # une PR existe déjà pour cette branche
            proprio = depot.split("/")[0]
            existantes = self._req(
                "GET",
                f"/repos/{depot}/pulls",
                params={"head": f"{proprio}:{branche}", "state": "open"},
            ).json()
            if existantes:
                return str(existantes[0]["html_url"])
            raise ErreurGitHub(f"PR impossible : {r.json().get('message', '')}")
        return str(r.json()["html_url"])
