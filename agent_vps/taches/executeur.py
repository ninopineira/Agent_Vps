"""Exécuteur (utilisateur agent) : prend les tâches CONFIRMÉES, une à la fois, et les mène au bout.

Étapes : projet (création éventuelle du dépôt privé) → miroir à jour → préparation de la branche
(codeur) → Claude Code (codeur, abonnement) → commit des restes (codeur) → lecture de la branche
dans le miroir → push + pull request (agent, jeton GitHub) → [projet vidéo : rendu final (codeur,
sans Claude) et copie des vidéos, une par partie] → résultat en base → bot Contrôle.
Claude Code ne pousse jamais lui-même et n'a aucun accès au jeton GitHub.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Any

from ..config import Publication, Settings
from ..db import Horloge, iso, utcnow
from . import depot
from .github import ServiceGitHub
from .gitops import ErreurGit, Miroirs
from .lanceur import Lanceur, Resultat
from .modeles import slug
from .publication import ErreurPublication, installer

log = logging.getLogger(__name__)
EN_COURS = ("en_cours", "annulation_demandee")


class Annulation(Exception):
    pass


class ErreurTache(RuntimeError):
    pass


def analyser_sortie(r: Resultat) -> dict[str, Any]:
    """Sortie `--output-format json` de Claude Code : dernier objet JSON de stdout."""
    for ligne in reversed(r.stdout.strip().splitlines()):
        ligne = ligne.strip()
        if ligne.startswith("{"):
            try:
                d = json.loads(ligne)
                if isinstance(d, dict):
                    return d
            except ValueError:
                continue
    return {
        "is_error": True,
        "result": (r.stderr or r.stdout).strip()[-1500:] or f"code de sortie {r.code}",
    }


def consigne_claude(
    t: dict[str, Any],
    branche: str,
    base: str,
    nouveau_projet: bool,
    publie: str | None = None,
    adresse: str = "",
    video: Path | None = None,
    parties_max: int = 5,
) -> str:
    lignes = [
        f"# Tâche n°{t['id']} — {t['titre']}",
        "",
        "Tu es lancé automatiquement sur le VPS de l'utilisateur, sans personne pour répondre à tes questions.",
        f"- Projet : {t['projet']}. Tu es sur la branche `{branche}`, créée depuis `{base}`.",
        "- Respecte le fichier CLAUDE.md du projet s'il existe.",
        "- Travaille par petits commits clairs (git add puis git commit).",
        "- Ne fais PAS de git push et ne modifie pas la configuration git : le système publie la branche "
        "et ouvre la pull request lui-même.",
        "- Bash n'accepte qu'une liste fermée de commandes, et une commande chaînée (`&&`, `;`, `|`) est "
        "refusée en entier si une seule de ses parties l'est. Tu es déjà à la racine du projet : lance "
        "une commande simple par appel, sans `cd` ni `git -C`, avec des chemins relatifs. Si une commande "
        "est refusée, relance-la seule ou passe par les outils Read/Write/Edit, au lieu de conclure que "
        "Bash est bloqué. Pour un essai jetable, travaille dans /tmp (libre d'accès) plutôt que dans le dépôt.",
        "- S'il manque une information, fais l'hypothèse la plus raisonnable et signale-la dans ton résumé.",
        "- Lance les tests ou vérifications disponibles avant de finir.",
        "- Termine par un résumé en français (10 lignes au plus) : ce qui a été fait, les tests lancés et "
        "leur résultat, ce qui reste à faire.",
    ]
    if nouveau_projet:
        lignes.append(
            "- C'est un NOUVEAU projet vide : crée la structure de base, un README.md et un CLAUDE.md "
            "qui décrit le projet et ses commandes de test."
        )
    if publie:
        lignes.append(
            f"- Le dossier `{publie}` est mis en ligne automatiquement depuis ta branche à la fin de "
            "la tâche : seuls les fichiers COMMITÉS dans ce dossier sont publiés (commite aussi les "
            "fichiers générés). Ne t'occupe pas du serveur web."
        )
        if adresse:
            lignes.append(
                f"- Ce dossier sera servi à l'adresse {adresse} : utilise des liens relatifs "
                "(pas de chemin commençant par `/`)."
            )
    if video:
        lignes += [
            "- C'est un projet VIDÉO. Utilise la skill video-2d-histoire et suis sa section « Sur le VPS ».",
            f"- Dossier de travail de la vidéo : `{video}` (crée-le avec mkdir -p), avec une partie par "
            "sous-dossier (partie-1, partie-2…) et commun.js si besoin. Voix, images et pages y restent, "
            "jamais dans le dépôt.",
            f"- Chaque partie dure au moins 60 s ; une série compte {parties_max} parties au plus, "
            "toutes faites dans cette tâche.",
            "- Ne lance PAS `video.py rendu` : le système rend toutes les parties après toi, puis les "
            "envoie sur Telegram.",
            f"- Quand les images de contrôle de toutes les parties sont bonnes, écris `{video}/rendu.json` : "
            '{"skill": "video-2d-histoire", "titre": "<titre>", "parties": <nombre de parties>}. '
            "Sans ce fichier, aucune vidéo n'est rendue.",
            f"- Dans le dépôt, commite seulement le texte : `episodes/{t['id']}/partie-N.js` (copie de "
            f"chaque histoire.js), `episodes/{t['id']}/sources.md` et `episodes/{t['id']}/commun.js` "
            "s'il existe (jamais de vidéo, "
            "d'image ni d'audio).",
        ]
    lignes += [
        "",
        "## Demande (transmise par Hermes, confirmée par l'utilisateur)",
        "",
        t["consigne"],
    ]
    return "\n".join(lignes) + "\n"


class Executeur:
    def __init__(
        self,
        settings: Settings,
        conn: sqlite3.Connection,
        lanceur: Lanceur,
        miroirs: Miroirs,
        github: ServiceGitHub | None,
        horloge: Horloge = utcnow,
    ) -> None:
        self.s, self.conn, self.lanceur, self.miroirs = settings, conn, lanceur, miroirs
        self.github, self.horloge = github, horloge

    # ------------------------------------------------------------------ boucle
    def tour(self) -> bool:
        """Traite au plus une tâche. Renvoie vrai si une tâche a été prise."""
        maintenant = self.horloge()
        debut_jour = maintenant.replace(hour=0, minute=0, second=0, microsecond=0)
        if depot.executions_depuis(self.conn, debut_jour) >= self.s.taches.executions_max_jour:
            return (
                False  # les tâches confirmées attendent le lendemain (le bot Contrôle le signale)
            )
        t = depot.prendre_suivante(self.conn, maintenant)
        if t is None:
            return False
        log.info("tâche prise", extra={"donnees": {"id": t["id"], "projet": t["projet"]}})
        self.executer(t)
        return True

    def executer(self, t: dict[str, Any]) -> None:
        try:
            self._etapes(t)
        except Annulation:
            depot.transition(self.conn, t["id"], EN_COURS, "annulee", fin=iso(self.horloge()))
        except Exception as e:
            log.exception("tâche en échec", extra={"donnees": {"id": t["id"]}})
            depot.transition(
                self.conn, t["id"], EN_COURS, "echouee", fin=iso(self.horloge()),
                erreur=f"{type(e).__name__} : {e}"[:800],
            )  # fmt: skip

    def _annulee(self, id_: int) -> bool:
        return depot.statut(self.conn, id_) == "annulation_demandee"

    def _verifier(self, id_: int) -> None:
        if self._annulee(id_):
            raise Annulation

    # ------------------------------------------------------------------ étapes
    def _projet(self, t: dict[str, Any]) -> dict[str, Any]:
        p = depot.projet(self.conn, t["projet"])
        if p is not None:
            return p
        maintenant = self.horloge()
        if t["depot_github"]:
            if self.github is None:
                raise ErreurTache("GitHub n'est pas configuré sur ce VPS")
            base = self.github.branche_defaut(t["depot_github"])
            return depot.enregistrer_projet(
                self.conn, t["projet"], t["depot_github"], base, maintenant
            )
        if t["nouveau"]:
            depot_gh = None
            if self.github is not None and self.s.github.creer_depots:
                depot_gh = self.github.creer_depot(t["projet"], t["titre"])
            return depot.enregistrer_projet(self.conn, t["projet"], depot_gh, "main", maintenant)
        raise ErreurTache(f"projet inconnu : {t['projet']}")

    def _etapes(self, t: dict[str, Any]) -> None:
        id_ = t["id"]
        p = self._projet(t)
        nom, depot_gh = p["nom"], p["depot_github"]
        base = t["branche_base"] or p["branche_base"]
        branche = f"{self.s.taches.branche_prefixe}/{id_}-{slug(t['titre'])}"
        self.miroirs.assurer(nom)
        if depot_gh:
            self.miroirs.synchroniser(nom, depot_gh)
        existantes = self.miroirs.branches(nom)
        base_existait = base in existantes
        if not base_existait and existantes:
            raise ErreurTache(
                f"branche de base introuvable : {base} (branches : {', '.join(existantes[:10])})"
            )
        self._verifier(id_)

        self.lanceur.preparer(nom, base, branche)
        dossier = Path(self.s.chemins.consignes)
        dossier.mkdir(parents=True, exist_ok=True)
        consigne = dossier / f"{id_}.md"
        pub, adresse, auto = self._publication(nom)
        video = self._dossier_video(nom, id_)
        parties_max = self.s.video.parties_max if self.s.video else 1
        consigne.write_text(
            consigne_claude(
                t, branche, base, not base_existait, pub.source if pub else None, adresse, video,
                parties_max,
            ),
            encoding="utf-8",
        )  # fmt: skip
        depot.mettre_a_jour(self.conn, id_, branche=branche)
        self._verifier(id_)

        duree_max = (
            self.s.video.duree_max_min if video and self.s.video else self.s.taches.duree_max_min
        )
        r = self.lanceur.executer(
            nom,
            consigne,
            int(t["max_tours"]),
            self.s.claude_code.modele,
            lambda: self._annulee(id_),
            duree_max * 60,
        )
        if r.interruption == "annulation":
            raise Annulation
        sortie = analyser_sortie(r)

        message = dossier / f"{id_}.commit.txt"
        message.write_text(
            f"Tâche n°{id_} : {t['titre']}\n\nTravail restant non commité par Claude Code.\n",
            encoding="utf-8",
        )
        self.lanceur.finaliser(nom, message)
        self.miroirs.recuperer(nom, [branche] if base_existait else [base, branche])
        n = self.miroirs.nb_commits(nom, base, branche)
        diff = self.miroirs.diffstat(nom, base, branche)

        pr_url = None
        if n > 0 and depot_gh and self.github is not None:
            if not base_existait:
                self.miroirs.pousser(nom, depot_gh, [base])
            self.miroirs.pousser(nom, depot_gh, [branche])
            corps = (
                f"Tâche n°{id_} proposée par Hermes et confirmée sur Telegram, réalisée par Claude Code.\n\n"
                f"## Demande\n\n{t['consigne']}\n\n## Résumé de Claude Code\n\n{sortie.get('result', '')}"
            )
            pr_url = self.github.ouvrir_pr(depot_gh, branche, base, f"[Hermes] {t['titre']}", corps)

        erreur = None
        if r.interruption == "delai":
            erreur = f"durée maximale atteinte ({duree_max} min) : travail partiel"
        elif sortie.get("is_error"):
            erreur = f"Claude Code : {sortie.get('subtype') or 'erreur'}"
        resume = str(sortie.get("result") or "")[:3000] or ("aucune modification" if n == 0 else "")
        if pub and not (auto and not self.miroirs.contient(nom, branche, pub.source)):
            # En tête : la ligne (et le lien) reste visible même si le résumé est tronqué.
            resume = f"{self._publier(nom, branche, pub, adresse, auto)}\n\n{resume}".strip()
        videos: list[Path] = []
        if video and erreur is None:
            videos, erreur = self._rendre(id_, video)
        depot.transition(
            self.conn,
            id_,
            EN_COURS,
            "echouee" if erreur else "reussie",
            fin=iso(self.horloge()),
            nb_commits=n,
            diffstat=diff,
            pr_url=pr_url,
            resume=resume,
            tours=sortie.get("num_turns"),
            cout_equivalent_usd=sortie.get("total_cost_usd"),
            erreur=erreur,
            video="\n".join(map(str, videos)) or None,  # une ligne par partie, dans l'ordre
        )
        log.info("tâche terminée", extra={"donnees": {"id": id_, "commits": n, "pr": bool(pr_url)}})

    def _dossier_video(self, nom: str, id_: int) -> Path | None:
        v = self.s.video
        return v.rendus / str(id_) if v and nom in v.projets else None

    def _rendre(self, id_: int, dossier: Path) -> tuple[list[Path], str | None]:
        """Rendu final de toutes les parties (agent-codeur rendre), puis copie pour le bot Contrôle.

        Renvoie (vidéos dans l'ordre des parties, erreur). Le rendu est fait hors de Claude Code.
        """
        v = self.s.video
        assert v is not None
        fichier = dossier / "rendu.json"
        if not fichier.is_file():
            return [], "pas de vidéo : Claude Code n'a pas écrit rendu.json"
        try:
            parties = json.loads(fichier.read_text(encoding="utf-8")).get("parties", 1)
        except (ValueError, AttributeError):
            return [], "rendu.json illisible"
        if not isinstance(parties, int) or not 1 <= parties <= v.parties_max:
            return (
                [],
                f"rendu.json : parties doit être un entier de 1 à {v.parties_max} ({parties!r})",
            )
        log.info("rendu vidéo", extra={"donnees": {"id": id_, "parties": parties}})
        r = self.lanceur.rendre(id_, lambda: self._annulee(id_), v.duree_max_rendu_min * 60)
        if r.interruption == "annulation":
            raise Annulation
        if r.interruption == "delai":
            return [], f"rendu vidéo trop long ({v.duree_max_rendu_min} min au plus)"
        if r.code != 0:
            return [], f"rendu vidéo en échec : {(r.stderr or r.stdout).strip()[-600:]}"
        v.envois.mkdir(parents=True, exist_ok=True)
        videos = []
        for k in range(1, parties + 1):
            p = dossier / f"partie-{k}"
            source = next(
                (f for f in (p / "video-telegram.mp4", p / "video.mp4") if f.is_file()), None
            )
            if source is None:
                return videos, f"rendu terminé sans video.mp4 pour la partie {k}"
            cible = v.envois / f"{id_}-{k}.mp4"
            shutil.copyfile(source, cible)
            videos.append(cible)
        return videos, None

    def _publication(self, nom: str) -> tuple[Publication | None, str, bool]:
        """(publication, adresse, automatique) du projet : réglage explicite, sinon publication_auto."""
        if nom in self.s.publication:
            return self.s.publication[nom], "", False
        a = self.s.publication_auto
        if a is None:
            return None, "", False
        adresse = f"{a.url.rstrip('/')}/{nom}/" if a.url else ""
        return Publication(source=a.source, cible=a.racine / nom), adresse, True

    def _publier(self, nom: str, branche: str, pub: Publication, adresse: str, auto: bool) -> str:
        """Met en ligne le dossier du projet. Un échec n'annule pas la tâche."""
        try:
            if auto and not pub.cible.is_dir():
                pub.cible.mkdir()  # publication_auto : premier envoi du projet
                os.chmod(pub.cible, 0o755)
            n = installer(self.miroirs.archive(nom, branche, pub.source), pub.source, pub.cible)
        except (ErreurGit, ErreurPublication, OSError) as e:
            log.warning("mise en ligne impossible", extra={"donnees": {"projet": nom}})
            return f"⚠️ Mise en ligne impossible : {e}"[:500]
        log.info("mise en ligne", extra={"donnees": {"projet": nom, "fichiers": n}})
        lien = f" : {adresse}" if adresse else ""
        return f"🌐 Mis en ligne ({n} fichier(s) de {pub.source}, branche {branche}){lien}"


def main() -> int:
    from .. import db
    from ..config import charger
    from ..journal import configurer
    from .github import GitHubAPI
    from .gitops import env_jeton_github
    from .lanceur import LanceurSudo

    configurer()
    s = charger()
    conn = db.connecter(s.chemins.base_agent, db.SCHEMA_AGENT)
    jeton = os.environ.get("GITHUB_TOKEN", "").strip()
    github = GitHubAPI(s.github, jeton) if s.github.active and jeton else None
    if s.github.active and not jeton:
        log.warning("GitHub activé mais GITHUB_TOKEN vide : les projets restent locaux")
    miroirs = Miroirs(
        s.chemins.miroirs,
        s.chemins.projets_codeur,
        env_auth=env_jeton_github(jeton) if jeton else None,
    )
    ex = Executeur(s, conn, LanceurSudo(s.chemins.lanceur_codeur), miroirs, github)
    log.info("exécuteur démarré")
    while True:
        try:
            if not ex.tour():
                time.sleep(s.taches.intervalle_s)
        except Exception:
            log.exception("erreur de l'exécuteur")
            time.sleep(30)
