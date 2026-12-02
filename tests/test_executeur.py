"""Exécuteur : vrais dépôts git locaux, faux GitHub (dépôts nus) et faux lanceur (même logique que agent-codeur)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from agent_vps.taches import depot
from agent_vps.taches.executeur import Executeur, analyser_sortie
from agent_vps.taches.gitops import Miroirs
from agent_vps.taches.lanceur import Resultat
from agent_vps.taches.mcp_serveur import Contexte, proposer_tache


@pytest.fixture(autouse=True)
def identite_git(monkeypatch):
    for k, v in {
        "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@t",
    }.items():  # fmt: skip
        monkeypatch.setenv(k, v)


def git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout


class FauxGitHub:
    """« GitHub » = dossier de dépôts nus locaux."""

    def __init__(self, racine: Path) -> None:
        self.racine, self.prs, self.crees = racine, [], []

    def url(self, depot_: str) -> str:
        return str(self.racine / (depot_.replace("/", "__") + ".git"))

    def branche_defaut(self, depot_: str) -> str:
        return "main"

    def creer_depot(self, nom: str, description: str) -> str:
        d = f"lonio/{nom}"
        git("init", "--bare", "-q", self.url(d))
        self.crees.append(d)
        return d

    def ouvrir_pr(self, depot_, branche, base, titre, corps):
        self.prs.append((depot_, branche, base, titre))
        return f"https://github.com/{depot_}/pull/{len(self.prs)}"

    def branches(self, depot_: str) -> list[str]:
        return git(
            "--git-dir", self.url(depot_), "for-each-ref", "--format=%(refname:short)", "refs/heads"
        ).split()


class FauxLanceur:
    """Reproduit agent-codeur sans sudo : copie de travail tirée du miroir, « Claude » qui commite."""

    def __init__(
        self, settings, fichiers: dict[str, str] | None = None, sortie: dict | None = None
    ) -> None:
        self.s = settings
        self.fichiers = fichiers if fichiers is not None else {"README.md": "Bonjour\n"}
        self.sortie = sortie or {
            "type": "result",
            "is_error": False,
            "result": "README ajouté.",
            "num_turns": 3,
            "total_cost_usd": 0.12,
        }
        self.pendant = None  # rappel exécuté pendant « Claude » (simulation d'annulation)
        self.consigne = ""

    def dossier(self, projet: str) -> Path:
        return Path(self.s.chemins.projets_codeur) / projet

    def preparer(self, projet, base, branche):
        d, miroir = self.dossier(projet), Path(self.s.chemins.miroirs) / f"{projet}.git"
        if not (d / ".git").exists():
            d.mkdir(parents=True)
            git("init", "-q", cwd=d)
            git("remote", "add", "origin", str(miroir), cwd=d)
        git("fetch", "-q", "--prune", "origin", cwd=d)
        if (
            subprocess.run(
                ["git", "rev-parse", "-q", "--verify", f"refs/remotes/origin/{base}"],
                cwd=d,
                capture_output=True,
            ).returncode
            == 0
        ):
            git("checkout", "-q", "-f", "-B", branche, f"origin/{base}", cwd=d)
        else:
            if (
                subprocess.run(
                    ["git", "rev-parse", "-q", "--verify", f"refs/heads/{base}"],
                    cwd=d,
                    capture_output=True,
                ).returncode
                != 0
            ):
                git("symbolic-ref", "HEAD", f"refs/heads/{base}", cwd=d)
                git("commit", "-q", "--allow-empty", "-m", "Initialisation du projet", cwd=d)
            git("checkout", "-q", "-f", "-B", branche, base, cwd=d)

    def executer(self, projet, consigne, max_tours, modele, arreter, delai_s):
        self.consigne = Path(consigne).read_text(encoding="utf-8")
        if self.pendant:
            self.pendant()
            if arreter():
                return Resultat(-15, "", "", "annulation")
        d = self.dossier(projet)
        for nom, contenu in self.fichiers.items():
            (d / nom).parent.mkdir(parents=True, exist_ok=True)
            (d / nom).write_text(contenu, encoding="utf-8")
        if self.fichiers:
            git("add", "-A", cwd=d)
            git("commit", "-q", "-m", "Travail de Claude", cwd=d)
        return Resultat(0, json.dumps(self.sortie), "")

    def finaliser(self, projet, message):
        d = self.dossier(projet)
        if git("status", "--porcelain", cwd=d).strip():
            git("add", "-A", cwd=d)
            git("commit", "-q", "-F", str(message), cwd=d)


@pytest.fixture
def gh(tmp_path):
    racine = tmp_path / "github"
    racine.mkdir()
    return FauxGitHub(racine)


def construire(settings, conn, horloge, gh, lanceur=None):
    lanceur = lanceur or FauxLanceur(settings)
    miroirs = Miroirs(settings.chemins.miroirs, settings.chemins.projets_codeur, url_depot=gh.url)
    return Executeur(settings, conn, lanceur, miroirs, gh, horloge), lanceur


def confirmer(ctx, conn, **args) -> int:
    id_ = proposer_tache(ctx, **args)["id"]
    assert depot.transition(conn, id_, ("proposee",), "confirmee")
    return id_


@pytest.fixture
def ctx(settings, conn, horloge):
    return Contexte(settings, conn, dict, horloge)


def test_rien_sans_confirmation(settings, conn, horloge, gh, ctx):
    proposer_tache(
        ctx,
        projet="site",
        titre="Créer le site",
        consigne="Un README qui dit bonjour.",
        nouveau=True,
    )
    ex, _ = construire(settings, conn, horloge, gh)
    assert ex.tour() is False  # une tâche seulement proposée n'est jamais exécutée
    assert gh.crees == []


def test_nouveau_projet_bout_en_bout(settings, conn, horloge, gh, ctx):
    id_ = confirmer(
        ctx,
        conn,
        projet="site",
        titre="Créer le site",
        consigne="Un README qui dit bonjour.",
        nouveau=True,
    )
    ex, lanceur = construire(settings, conn, horloge, gh)
    assert ex.tour() is True
    t = depot.tache(conn, id_)
    assert t["statut"] == "reussie", t["erreur"]
    assert t["branche"] == f"hermes/{id_}-creer-le-site"
    assert t["nb_commits"] == 1 and t["pr_url"].endswith("/pull/1")
    assert t["resume"] == "README ajouté." and t["tours"] == 3
    assert gh.crees == ["lonio/site"]
    assert set(gh.branches("lonio/site")) == {"main", t["branche"]}
    assert gh.prs[0][1:3] == (t["branche"], "main")
    assert "sans `cd` ni `git -C`" in lanceur.consigne  # pièges de la tâche n°7
    assert (
        "NOUVEAU projet vide" in lanceur.consigne
        and "Un README qui dit bonjour." in lanceur.consigne
    )
    assert depot.projet(conn, "site")["depot_github"] == "lonio/site"


def test_depot_existant_et_deuxieme_tache(settings, conn, horloge, gh, ctx, tmp_path):
    # Dépôt « GitHub » existant avec un commit sur main
    travail = tmp_path / "amorce"
    travail.mkdir()
    git("init", "-q", "-b", "main", cwd=travail)
    (travail / "app.py").write_text("print('v1')\n", encoding="utf-8")
    git("add", "-A", cwd=travail)
    git("commit", "-q", "-m", "v1", cwd=travail)
    git("init", "--bare", "-q", gh.url("lonio/appli"))
    git("push", "-q", gh.url("lonio/appli"), "main", cwd=travail)

    a = confirmer(
        ctx,
        conn,
        projet="appli",
        titre="Ajouter un test",
        consigne="Ajouter un fichier de test.",
        depot_github="lonio/appli",
    )
    ex, lanceur = construire(
        settings, conn, horloge, gh, FauxLanceur(settings, {"test_app.py": "def test(): pass\n"})
    )
    ex.tour()
    assert depot.tache(conn, a)["statut"] == "reussie"
    assert depot.tache(conn, a)["diffstat"].startswith("1 file changed")
    # Deuxième tâche sur le même projet : repart de main, pas de la branche précédente
    b = confirmer(
        ctx, conn, projet="appli", titre="Autre chose", consigne="Modifier app.py pour afficher v2."
    )
    lanceur.fichiers = {"app.py": "print('v2')\n"}
    ex.tour()
    tb = depot.tache(conn, b)
    assert tb["statut"] == "reussie" and tb["nb_commits"] == 1
    assert not (lanceur.dossier("appli") / "test_app.py").exists()
    assert len(gh.prs) == 2 and gh.crees == []


def test_aucune_modification(settings, conn, horloge, gh, ctx):
    id_ = confirmer(
        ctx,
        conn,
        projet="vide",
        titre="Rien à faire",
        consigne="Vérifier que tout va bien.",
        nouveau=True,
    )
    ex, _ = construire(
        settings,
        conn,
        horloge,
        gh,
        FauxLanceur(settings, {}, {"is_error": False, "result": "", "num_turns": 1}),
    )
    ex.tour()
    t = depot.tache(conn, id_)
    assert t["statut"] == "reussie" and t["nb_commits"] == 0 and t["pr_url"] is None
    assert t["resume"] == "aucune modification"


def test_annulation_pendant_claude(settings, conn, horloge, gh, ctx):
    id_ = confirmer(
        ctx,
        conn,
        projet="site",
        titre="Long travail",
        consigne="Un très long travail.",
        nouveau=True,
    )
    ex, lanceur = construire(settings, conn, horloge, gh)
    lanceur.pendant = lambda: depot.transition(conn, id_, ("en_cours",), "annulation_demandee")
    ex.tour()
    assert depot.statut(conn, id_) == "annulee"
    assert gh.prs == []


def test_erreur_claude(settings, conn, horloge, gh, ctx):
    id_ = confirmer(
        ctx, conn, projet="site", titre="Échec", consigne="Quelque chose qui échoue.", nouveau=True
    )
    sortie = {
        "is_error": True,
        "subtype": "error_max_turns",
        "result": "Pas fini.",
        "num_turns": 25,
    }
    ex, _ = construire(settings, conn, horloge, gh, FauxLanceur(settings, {"a.txt": "x"}, sortie))
    ex.tour()
    t = depot.tache(conn, id_)
    assert t["statut"] == "echouee" and "error_max_turns" in t["erreur"]
    assert t["pr_url"]  # le travail partiel est quand même publié pour relecture


def test_branche_de_base_introuvable(settings, conn, horloge, gh, ctx, tmp_path):
    travail = tmp_path / "amorce"
    travail.mkdir()
    git("init", "-q", "-b", "main", cwd=travail)
    git("commit", "-q", "--allow-empty", "-m", "v1", cwd=travail)
    git("init", "--bare", "-q", gh.url("lonio/x"))
    git("push", "-q", gh.url("lonio/x"), "main", cwd=travail)
    id_ = confirmer(
        ctx,
        conn,
        projet="x",
        titre="Sur dev",
        consigne="Travailler sur dev.",
        depot_github="lonio/x",
        branche_base="dev",
    )
    ex, _ = construire(settings, conn, horloge, gh)
    ex.tour()
    t = depot.tache(conn, id_)
    assert t["statut"] == "echouee" and "introuvable" in t["erreur"]


def test_plafond_journalier(settings, conn, horloge, gh, ctx):
    ex, _ = construire(settings, conn, horloge, gh)
    reste = confirmer(
        ctx,
        conn,
        projet="dernier",
        titre="Tâche",
        consigne="Un README qui dit bonjour.",
        nouveau=True,
    )
    # Exécutions déjà lancées aujourd'hui, jusqu'au plafond
    for _ in range(settings.taches.executions_max_jour):
        conn.execute(
            "INSERT INTO taches (cree_le, projet, titre, consigne, max_tours, statut, nonce, debut) "
            "VALUES (?, 'p', 't', 'c', 1, 'reussie', 'n', ?)",
            (horloge().isoformat(), horloge().isoformat()),
        )
    assert ex.tour() is False and depot.statut(conn, reste) == "confirmee"
    horloge.dt = horloge.dt.replace(day=horloge.dt.day + 1)  # le lendemain, elle part
    assert ex.tour() is True and depot.statut(conn, reste) == "reussie"


def test_analyser_sortie():
    assert (
        analyser_sortie(Resultat(0, 'bruit\n{"is_error": false, "result": "ok"}\n', ""))["result"]
        == "ok"
    )
    r = analyser_sortie(Resultat(1, "", "Login expired"))
    assert r["is_error"] is True and "Login expired" in r["result"]


def test_mise_en_ligne_automatique(tmp_path, conn, horloge, gh, ctx):
    from conftest import settings_de_test

    cible = tmp_path / "www" / "edt"
    cible.mkdir(parents=True)
    (cible / "ancien.html").write_text("périmé", encoding="utf-8")
    s = settings_de_test(tmp_path, publication={"edt": {"source": "web/edt", "cible": str(cible)}})
    id_ = confirmer(
        ctx, conn, projet="edt", titre="Page", consigne="Générer la page.", nouveau=True
    )
    lanceur = FauxLanceur(s, {"web/edt/index.html": "<h1>EDT</h1>", "web/autre.txt": "privé"})
    ex, _ = construire(s, conn, horloge, gh, lanceur)
    ex.tour()
    t = depot.tache(conn, id_)
    assert t["statut"] == "reussie", t["erreur"]
    assert "Mis en ligne (1 fichier(s) de web/edt" in t["resume"]
    assert sorted(p.name for p in cible.iterdir()) == ["index.html"]  # ancien fichier retiré
    assert (cible / "index.html").read_text(encoding="utf-8") == "<h1>EDT</h1>"
    assert "`web/edt` est mis en ligne automatiquement" in lanceur.consigne


def test_mise_en_ligne_impossible_ne_fait_pas_echouer(tmp_path, conn, horloge, gh, ctx):
    from conftest import settings_de_test

    pub = {"edt": {"source": "web/edt", "cible": str(tmp_path / "absente")}}
    s = settings_de_test(tmp_path, publication=pub)
    id_ = confirmer(
        ctx, conn, projet="edt", titre="Page", consigne="Générer la page.", nouveau=True
    )
    ex, _ = construire(s, conn, horloge, gh, FauxLanceur(s, {"web/edt/index.html": "x"}))
    ex.tour()
    t = depot.tache(conn, id_)
    assert t["statut"] == "reussie" and t["pr_url"]
    assert "Mise en ligne impossible : dossier cible absent" in t["resume"]


def test_publication_auto_de_tout_projet(tmp_path, conn, horloge, gh, ctx):
    from conftest import settings_de_test

    racine = tmp_path / "sites"
    racine.mkdir()
    auto = {"racine": str(racine), "url": "https://exemple.sslip.io"}
    s = settings_de_test(tmp_path, publication_auto=auto)
    # Projet avec public/ : publié dans racine/<projet>, lien annoncé
    a = confirmer(ctx, conn, projet="blog", titre="Blog", consigne="Une page web.", nouveau=True)
    lanceur = FauxLanceur(s, {"public/index.html": "<p>blog</p>", "src/app.py": "x"})
    ex, _ = construire(s, conn, horloge, gh, lanceur)
    ex.tour()
    ta = depot.tache(conn, a)
    assert "https://exemple.sslip.io/blog/" in ta["resume"]
    assert (racine / "blog" / "index.html").read_text(encoding="utf-8") == "<p>blog</p>"
    assert "https://exemple.sslip.io/blog/" in lanceur.consigne
    # Projet sans public/ : rien n'est publié, aucun message
    b = confirmer(
        ctx, conn, projet="outil", titre="Outil", consigne="Un petit script.", nouveau=True
    )
    lanceur.fichiers = {"outil.py": "print(1)\n"}
    ex.tour()
    assert "ligne" not in depot.tache(conn, b)["resume"]
    assert not (racine / "outil").exists()
