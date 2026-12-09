"""Logique du bot Contrôle, sans Telegram (testable) : propositions, boutons, commandes, alertes."""

from __future__ import annotations

import hmac
import sqlite3
from dataclasses import dataclass, field
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from ..config import Settings
from ..db import Horloge, iso, parse, utcnow
from ..taches import depot
from ..taches.modeles import Proposition


class ClientBudget(Protocol):
    def etat(self) -> dict[str, Any]: ...
    def forcer_local(self, actif: bool) -> dict[str, Any]: ...


@dataclass
class Reponse:
    texte: str
    boutons: list[list[tuple[str, str]]] = field(default_factory=list)


@dataclass
class Notification:
    tache_id: int
    statut: str
    texte: str
    boutons: list[list[tuple[str, str]]] = field(default_factory=list)
    editer: int | None = None  # identifiant du message à modifier au lieu d'en envoyer un nouveau
    videos: list[str] = field(default_factory=list)  # MP4 à envoyer après le message, dans l'ordre


AIDE = (
    "Bot Contrôle de l'agent du VPS.\n"
    "Les tâches proposées par Hermes arrivent ici : « Lancer » ou « Refuser ».\n\n"
    "/taches — dernières tâches\n"
    "/tache N — détail d'une tâche\n"
    "/annuler N — annuler (ou arrêter) une tâche\n"
    "/video [thème] — vidéo 2D racontée (ou série en parties), lancée tout de suite\n"
    "/budget — dépense API du mois\n"
    "/local on|off — forcer le modèle local pour Hermes\n"
    "/aide — cette aide"
)
EMOJI = {
    "proposee": "📝",
    "confirmee": "▶️",
    "en_cours": "⏳",
    "annulation_demandee": "🛑",
    "annulee": "🚫",
    "refusee": "❌",
    "expiree": "⌛",
    "reussie": "✅",
    "echouee": "⚠️",
}
SKILL_VIDEO = "video-2d-histoire"


def tronquer(texte: str | None, n: int) -> str:
    t = (texte or "").strip()
    return t if len(t) <= n else t[: n - 1] + "…"


class ServiceControle:
    def __init__(
        self,
        settings: Settings,
        conn: sqlite3.Connection,
        chat_id: int,
        budget: ClientBudget,
        horloge: Horloge = utcnow,
    ) -> None:
        self.s, self.conn, self.chat_id, self.budget, self.horloge = (
            settings,
            conn,
            chat_id,
            budget,
            horloge,
        )
        self.tz = ZoneInfo(settings.controle.fuseau_affichage)

    def autoriser(self, user_id: int | None, type_chat: str | None) -> bool:
        """Seul l'utilisateur configuré, en conversation privée. Aucune réponse aux autres."""
        return user_id == self.chat_id and type_chat == "private"

    def _heure(self, s: str | None) -> str:
        return parse(s).astimezone(self.tz).strftime("%d/%m %H:%M") if s else "—"

    # ------------------------------------------------------------------ textes
    def texte_proposition(self, t: dict[str, Any]) -> str:
        p = depot.projet(self.conn, t["projet"])
        if p:
            cible = f"{t['projet']} ({p['depot_github'] or 'local'})"
        elif t["nouveau"]:
            gh = self.s.github
            if gh.active and gh.creer_depots and gh.proprietaire:
                cible = f"{t['projet']} — NOUVEAU : dépôt GitHub privé {gh.proprietaire}/{t['projet']} sera créé"
            else:
                cible = f"{t['projet']} — NOUVEAU projet local (sur le VPS)"
        else:
            cible = f"{t['projet']} — dépôt existant {t['depot_github']} (sera cloné)"
        return (
            f"📝 Tâche proposée par Hermes — n°{t['id']}\n\n"
            f"Projet : {cible}\n"
            f"Titre : {t['titre']}\n"
            f"Base : {t['branche_base'] or 'branche par défaut'}\n"
            f"Limites : {t['max_tours']} tours, {self._duree_max(t['projet'])} min\n\n"
            f"Consigne :\n{tronquer(t['consigne'], self.s.controle.limite_consigne)}\n\n"
            f"Expire dans {self.s.taches.expiration_proposition_min} min si tu ne réponds pas."
        )

    def _duree_max(self, projet: str) -> int:
        """Durée maximale de Claude Code pour ce projet (minutes), comme l'exécuteur."""
        v = self.s.video
        return v.duree_max_min if v and projet in v.projets else self.s.taches.duree_max_min

    def texte_resultat(self, t: dict[str, Any]) -> str:
        lignes = [f"{EMOJI[t['statut']]} Tâche n°{t['id']} — {t['projet']} : {t['titre']}"]
        if t["statut"] == "reussie":
            lignes.append("Terminée.")
        elif t["statut"] == "echouee":
            lignes.append(f"En échec : {t['erreur'] or 'erreur inconnue'}")
        elif t["statut"] == "annulee":
            lignes.append("Annulée.")
        if t["branche"]:
            lignes.append(f"Branche : {t['branche']}")
        if t["nb_commits"] is not None:
            lignes.append(
                f"Commits : {t['nb_commits']}" + (f" ({t['diffstat']})" if t["diffstat"] else "")
            )
        if t["pr_url"]:
            lignes.append(f"Pull request : {t['pr_url']}")
        if t["resume"]:
            lignes.append(
                f"\nRésumé de Claude Code :\n{tronquer(t['resume'], self.s.controle.limite_resume)}"
            )
        return "\n".join(lignes)

    # ------------------------------------------------------------------ notifications
    def notifications(self) -> list[Notification]:
        depot.expirer(self.conn, self.horloge(), self.s.taches.expiration_proposition_min)
        res: list[Notification] = []
        for t in depot.a_notifier(self.conn):
            st, id_ = t["statut"], t["id"]
            if st == "proposee":
                res.append(
                    Notification(
                        id_, st, self.texte_proposition(t),
                        [[("✅ Lancer", f"lancer:{id_}:{t['nonce']}"), ("❌ Refuser", f"refuser:{id_}:{t['nonce']}")]],
                    )
                )  # fmt: skip
            elif st in ("expiree", "refusee"):
                res.append(
                    Notification(
                        id_, st, f"{EMOJI[st]} Tâche n°{id_} {'expirée' if st == 'expiree' else 'refusée'} : {t['titre']}",
                        editer=t["message_id"],
                    )
                )  # fmt: skip
            elif st == "confirmee":
                res.append(
                    Notification(
                        id_,
                        st,
                        f"▶️ Tâche n°{id_} confirmée : {t['titre']}\nEn file d'attente.",
                        editer=t["message_id"],
                    )
                )
            elif st == "en_cours":
                res.append(
                    Notification(
                        id_, st, f"⏳ Claude Code travaille sur la tâche n°{id_} ({t['projet']})…"
                    )
                )
            elif st in ("reussie", "echouee", "annulee"):
                videos = [v for v in (t.get("video") or "").splitlines() if v]
                res.append(Notification(id_, st, self.texte_resultat(t), videos=videos))
            else:  # annulation_demandee : déjà annoncé par la réponse à /annuler
                depot.marquer_notifie(self.conn, id_, st, None)
        return res

    def notifie(self, n: Notification, message_id: int | None) -> None:
        depot.marquer_notifie(
            self.conn, n.tache_id, n.statut, message_id if n.statut == "proposee" else None
        )

    # ------------------------------------------------------------------ boutons
    def bouton(self, donnees: str) -> Reponse:
        try:
            action, id_txt, nonce = donnees.split(":")
            id_ = int(id_txt)
        except ValueError:
            return Reponse("Bouton inconnu.")
        t = depot.tache(self.conn, id_)
        if t is None or not hmac.compare_digest(nonce, t["nonce"]):
            return Reponse("Tâche inconnue.")
        maintenant = self.horloge()
        if action == "lancer":
            ok = depot.transition(
                self.conn, id_, ("proposee",), "confirmee", confirme_le=iso(maintenant)
            )
            texte = (
                f"▶️ Tâche n°{id_} confirmée : {t['titre']}\nEn file d'attente."
                if ok
                else f"Tâche n°{id_} : déjà {depot.statut(self.conn, id_)}, rien à faire."
            )
            nouveau = "confirmee"
        elif action == "refuser":
            ok = depot.transition(self.conn, id_, ("proposee",), "refusee", fin=iso(maintenant))
            texte = (
                f"❌ Tâche n°{id_} refusée : {t['titre']}"
                if ok
                else f"Tâche n°{id_} : déjà {depot.statut(self.conn, id_)}."
            )
            nouveau = "refusee"
        else:
            return Reponse("Bouton inconnu.")
        depot.audit(self.conn, maintenant, "utilisateur", action, ok, {"tache": id_})
        if ok:
            depot.marquer_notifie(
                self.conn, id_, nouveau, None
            )  # le message du bouton est modifié par le bot
        return Reponse(texte)

    # ------------------------------------------------------------------ commandes
    def commande(self, nom: str, args: list[str]) -> Reponse:
        nom = nom.split("@")[0].lower()
        if nom in ("/start", "/aide", "/help"):
            return Reponse(AIDE)
        if nom == "/taches":
            ts = depot.recentes(self.conn, 10)
            if not ts:
                return Reponse("Aucune tâche pour l'instant.")
            return Reponse(
                "\n".join(
                    f"{EMOJI[t['statut']]} n°{t['id']} {t['projet']} — {tronquer(t['titre'], 50)} ({self._heure(t['cree_le'])})"
                    for t in ts
                )
            )
        if nom == "/tache" and args and args[0].isdigit():
            t = depot.tache(self.conn, int(args[0]))
            return Reponse(self.texte_resultat(t) if t else "Tâche inconnue.")
        if nom == "/annuler" and args and args[0].isdigit():
            return self.annuler(int(args[0]))
        if nom == "/video":
            return self.video(" ".join(args))
        if nom == "/budget":
            return Reponse(self.texte_budget())
        if nom == "/local" and args and args[0].lower() in ("on", "off"):
            try:
                e = self.budget.forcer_local(args[0].lower() == "on")
            except Exception as ex:
                return Reponse(f"Proxy de budget injoignable ({type(ex).__name__}).")
            depot.audit(self.conn, self.horloge(), "utilisateur", "local", True, {"actif": args[0]})
            return Reponse(f"Mode d'Hermes : {e['mode']} ({e['raison']}).")
        return Reponse("Commande inconnue. /aide")

    def video(self, theme: str) -> Reponse:
        """Tâche vidéo demandée par l'utilisateur lui-même : créée déjà confirmée (règle 1 respectée)."""
        v = self.s.video
        if v is None:
            return Reponse("Vidéos non activées : section video de config.yaml.")
        theme = " ".join(theme.split())
        if len(theme) > self.s.taches.consigne_max_caracteres - 300:
            return Reponse("Thème trop long.")
        projet = v.projets[0]
        voix = v.voix[depot.nombre_taches(self.conn, projet) % len(v.voix)]  # à tour de rôle
        consigne = (
            f"Fais une vidéo de vulgarisation scientifique avec la skill {SKILL_VIDEO} : au moins "
            f"une minute ; si le sujet le mérite, une série de 2 à {v.parties_max} parties, toutes "
            f"faites dans cette tâche. Voix : {voix} (toutes les parties), sauf si l'utilisateur "
            "en demande une autre. "
        ) + (
            f"Thème et indications de l'utilisateur : {theme}"
            if theme
            else "Thème libre : choisis toi-même le sujet scientifique et le nombre de parties."
        )
        p = Proposition(
            projet=projet,
            titre=f"Vidéo : {tronquer(theme, 60) or 'thème libre'}",
            consigne=consigne,
            nouveau=depot.projet(self.conn, projet) is None,
        )
        maintenant = self.horloge()
        t = depot.creer_proposition(self.conn, p, v.max_tours, maintenant, origine="utilisateur")
        depot.transition(
            self.conn, t["id"], ("proposee",), "confirmee", confirme_le=iso(maintenant)
        )
        depot.marquer_notifie(self.conn, t["id"], "confirmee", None)  # annoncé par cette réponse
        depot.audit(self.conn, maintenant, "utilisateur", "video", True, {"tache": t["id"]})
        return Reponse(f"▶️ Tâche n°{t['id']} confirmée : {p.titre}\nEn file d'attente.")

    def annuler(self, id_: int) -> Reponse:
        maintenant = iso(self.horloge())
        if depot.transition(self.conn, id_, ("proposee",), "refusee", fin=maintenant):
            depot.marquer_notifie(self.conn, id_, "refusee", None)
            return Reponse(f"❌ Tâche n°{id_} refusée.")
        if depot.transition(self.conn, id_, ("confirmee",), "annulee", fin=maintenant):
            return Reponse(f"🚫 Tâche n°{id_} annulée avant son démarrage.")
        if depot.transition(self.conn, id_, ("en_cours",), "annulation_demandee"):
            return Reponse(
                f"🛑 Arrêt demandé pour la tâche n°{id_} : Claude Code va être interrompu."
            )
        st = depot.statut(self.conn, id_)
        return Reponse(
            "Tâche inconnue." if st is None else f"Tâche n°{id_} : {st}, rien à annuler."
        )

    # ------------------------------------------------------------------ budget
    def texte_budget(self) -> str:
        try:
            e = self.budget.etat()
        except Exception as ex:
            return f"Proxy de budget injoignable ({type(ex).__name__})."
        return (
            f"Budget API de {e['mois']} : {e['depense_eur']:.2f} € / {e['plafond_eur']:g} € "
            f"({e['part']:.0%})\nMode d'Hermes : {e['mode']} — {e['raison']}\n"
            f"Requêtes : {e['requetes_api']} API, {e['requetes_locales']} locales"
        )

    def alertes_budget(self) -> list[str]:
        try:
            e = self.budget.etat()
        except Exception:
            return []
        res = []
        for seuil in sorted(self.s.budget.seuils_alerte):
            if e["part"] >= seuil and not depot.alerte_deja_envoyee(
                self.conn, f"budget:{e['mois']}:{seuil}", self.horloge()
            ):
                suite = (
                    "Hermes passe sur le modèle local jusqu'au mois prochain." if seuil >= 1 else ""
                )
                res.append(
                    f"💶 Budget API : {seuil:.0%} atteint ({e['depense_eur']:.2f} € / {e['plafond_eur']:g} €). {suite}".strip()
                )
        return res
