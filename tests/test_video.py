"""Vidéos : minutage des mots (tts.py des skills), parcours de l'exécuteur, base, bot Contrôle, scripts."""

from __future__ import annotations

import importlib.util
import itertools
import json
import re
import sqlite3
from pathlib import Path

import pytest
from conftest import settings_de_test
from test_executeur import (
    FauxGitHub,
    FauxLanceur,
    confirmer,
    construire,
    identite_git,  # noqa: F401  (fixture automatique : identité git)
)

from agent_vps import db
from agent_vps.controle.service import ServiceControle
from agent_vps.taches import depot
from agent_vps.taches.lanceur import Resultat
from agent_vps.taches.mcp_serveur import Contexte

RACINE = Path(__file__).resolve().parents[1]
SKILLS = RACINE / "video" / "skills"


def charger_tts():
    spec = importlib.util.spec_from_file_location(
        "tts_video", SKILLS / "video-3d-ville" / "scripts" / "tts.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # rien ne s'exécute à l'import (main sous __name__)
    return module


tts = charger_tts()


# ---------------------------------------------------------------- minutage des mots
def test_mots_du_texte():
    assert tts.mots_du_texte("Sur l'île de Pointe-Grise, tout — le monde !") == [
        "Sur", "l'île", "de", "Pointe-Grise", "tout", "le", "monde",
    ]  # fmt: skip


def test_aligner_decoupages_differents():
    mots = ["Sur", "l'île", "de", "Pointe-Grise"]
    entendus = [
        ("Sur", 0.10, 0.30), ("l'", 0.30, 0.35), ("île", 0.35, 0.60), ("de", 0.60, 0.70),
        ("Pointe", 0.70, 1.00), ("-Grise.", 1.00, 1.40),
    ]  # fmt: skip
    assert tts.aligner(mots, entendus, 1.5) == [
        ["Sur", 0.1, 0.3], ["l'île", 0.3, 0.6], ["de", 0.6, 0.7], ["Pointe-Grise", 0.7, 1.4],
    ]  # fmt: skip


def test_aligner_mot_non_entendu_et_accents():
    mots = ["Marius", "était", "là", "hier"]
    entendus = [("Marius", 0.0, 0.5), ("etait", 0.5, 0.8), ("hier", 1.2, 1.5)]
    r = tts.aligner(mots, entendus, 1.6)
    assert [m for m, _, _ in r] == mots
    assert r[1][1:] == [0.5, 0.8]  # accent ignoré
    assert r[2][1] == pytest.approx(0.8) and r[2][2] == pytest.approx(1.2)  # entre ses voisins
    assert all(a[1] <= b[1] for a, b in itertools.pairwise(r))


def test_aligner_rien_entendu():
    r = tts.aligner(["un", "deux"], [], 1.0)
    assert r == [["un", 0.0, 0.5], ["deux", 0.5, 1.0]]


def test_tempo():
    assert tts.tempo("+8%") == pytest.approx(1.08)
    assert tts.tempo("-10%") == pytest.approx(0.9)
    with pytest.raises(SystemExit):
        tts.tempo("vite")


def test_voix_de_la_banque(tmp_path, monkeypatch):
    monkeypatch.setattr(tts, "VOIX_DIR", tmp_path)
    (tmp_path / "conteur-grave.wav").write_bytes(b"RIFF")
    (tmp_path / "conteur-grave.txt").write_text("fr — homme, conteur\nautre", encoding="utf-8")
    assert tts.liste_voix() == [("conteur-grave", "fr — homme, conteur")]
    assert tts.voix("conteur-grave") == tmp_path / "conteur-grave.wav"
    for nom in ("inconnue", "../etc/passwd", ""):
        with pytest.raises(SystemExit):
            tts.voix(nom)


# ---------------------------------------------------------------- skills
def test_skills_version_vps():
    for nom in ("tts.py", "make.py"):
        a, b = (SKILLS / s / "scripts" / nom for s in ("video-3d-ville", "video-3d-absurde"))
        assert a.read_bytes() == b.read_bytes(), f"{nom} doit être identique dans les deux skills"
    for skill in SKILLS.iterdir():
        texte = (skill / "SKILL.md").read_text(encoding="utf-8")
        assert re.search(r"^name: " + re.escape(skill.name) + "$", texte, re.M)
        assert "edge-tts" not in texte and "Neural" not in texte, skill.name
        assert "--dir <dossier>" in texte and "rendu.json" in texte
        assert "allowed-tools" not in texte
        assert "--engine" in (skill / "scripts" / "scene3d.py").read_text(encoding="utf-8")
        exemple = json.loads((skill / "assets" / "story.example.json").read_text(encoding="utf-8"))
        assert re.fullmatch(r"[a-z0-9][a-z0-9_-]*", exemple["voice"])


# ---------------------------------------------------------------- exécuteur
class LanceurVideo(FauxLanceur):
    """« Claude » prépare la vidéo dans rendus/<n°> ; « rendre » produit un MP4."""

    def __init__(self, settings, rendu_json=True, code_rendu=0, interruption=None):
        super().__init__(settings, {"episodes/x.json": "{}"})
        self.rendu_json, self.code_rendu, self.interruption = rendu_json, code_rendu, interruption
        self.rendus: list[int] = []

    def executer(self, projet, consigne, max_tours, modele, arreter, delai_s):
        d = self.s.video.rendus / Path(consigne).stem
        d.mkdir(parents=True)
        (d / "story.json").write_text("{}", encoding="utf-8")
        if self.rendu_json:
            (d / "rendu.json").write_text('{"skill": "video-3d-ville"}', encoding="utf-8")
        return super().executer(projet, consigne, max_tours, modele, arreter, delai_s)

    def rendre(self, tache, arreter, delai_s):
        self.rendus.append(tache)
        if self.code_rendu == 0 and self.interruption is None:
            (self.s.video.rendus / str(tache) / "video.mp4").write_bytes(b"mp4")
        return Resultat(self.code_rendu, "", "Blender a planté", self.interruption)


@pytest.fixture
def gh(tmp_path):
    racine = tmp_path / "github"
    racine.mkdir()
    return FauxGitHub(racine)


@pytest.fixture
def s_video(tmp_path):
    return settings_de_test(
        tmp_path,
        video={
            "projets": ["videos"],
            "rendus": str(tmp_path / "rendus"),
            "envois": str(tmp_path / "envois"),
        },
    )


def lancer(s, conn, horloge, gh, lanceur):
    ctx = Contexte(s, conn, dict, horloge)
    nouveau = depot.projet(conn, "videos") is None
    id_ = confirmer(
        ctx, conn, projet="videos", titre="Le phare", consigne="Une légende.", nouveau=nouveau
    )
    ex, _ = construire(s, conn, horloge, gh, lanceur)
    ex.tour()
    return id_, depot.tache(conn, id_)


def test_video_bout_en_bout(s_video, conn, horloge, gh):
    lanceur = LanceurVideo(s_video)
    id_, t = lancer(s_video, conn, horloge, gh, lanceur)
    assert t["statut"] == "reussie", t["erreur"]
    assert lanceur.rendus == [id_]
    assert t["video"] == str(s_video.video.envois / f"{id_}.mp4")
    assert Path(t["video"]).read_bytes() == b"mp4"
    assert t["pr_url"]  # l'histoire est publiée comme d'habitude
    assert f"`{s_video.video.rendus / str(id_)}`" in lanceur.consigne
    assert "Ne lance NI le rendu final" in lanceur.consigne
    assert f"episodes/{id_}.json" in lanceur.consigne


def test_video_sans_rendu_json(s_video, conn, horloge, gh):
    lanceur = LanceurVideo(s_video, rendu_json=False)
    _, t = lancer(s_video, conn, horloge, gh, lanceur)
    assert t["statut"] == "echouee" and "rendu.json" in t["erreur"]
    assert lanceur.rendus == [] and t["video"] is None


def test_video_rendu_en_echec(s_video, conn, horloge, gh):
    _, t = lancer(s_video, conn, horloge, gh, LanceurVideo(s_video, code_rendu=2))
    assert t["statut"] == "echouee" and "Blender a planté" in t["erreur"]
    _, t = lancer(s_video, conn, horloge, gh, LanceurVideo(s_video, interruption="delai"))
    assert t["statut"] == "echouee" and "trop long" in t["erreur"]


def test_projet_ordinaire_sans_video(s_video, conn, horloge, gh):
    ctx = Contexte(s_video, conn, dict, horloge)
    id_ = confirmer(ctx, conn, projet="site", titre="Site", consigne="Un README.", nouveau=True)
    ex, lanceur = construire(s_video, conn, horloge, gh)
    ex.tour()
    assert depot.tache(conn, id_)["statut"] == "reussie"
    assert "VIDÉO" not in lanceur.consigne


# ---------------------------------------------------------------- base et bot
def test_colonne_video_ajoutee_a_une_base_existante(tmp_path):
    chemin = tmp_path / "ancienne.db"
    ancien = db.SCHEMA_AGENT.replace(",\n    video TEXT\n", "\n")
    assert ancien != db.SCHEMA_AGENT
    sqlite3.connect(chemin).executescript(ancien)
    conn = db.connecter(chemin, db.SCHEMA_AGENT)
    assert "video" in {r[1] for r in conn.execute("PRAGMA table_info(taches)")}
    db.connecter(chemin, db.SCHEMA_AGENT)  # deuxième passage : rien à faire
    db.connecter(tmp_path / "budget.db", db.SCHEMA_BUDGET)  # autre base : ignorée


def test_notification_avec_video(settings, conn, horloge):
    conn.execute(
        "INSERT INTO taches (cree_le, projet, titre, consigne, max_tours, statut, nonce, video) "
        "VALUES (?, 'videos', 'Le phare', 'c', 1, 'reussie', 'n', '/srv/agent/videos/1.mp4')",
        (horloge().isoformat(),),
    )
    service = ServiceControle(settings, conn, 42, budget=None, horloge=horloge)  # type: ignore[arg-type]
    (n,) = service.notifications()
    assert n.video == "/srv/agent/videos/1.mp4"


# ---------------------------------------------------------------- scripts
def test_lanceur_rendre():
    texte = (RACINE / "claude" / "agent-codeur").read_text(encoding="utf-8")
    assert "rendre)" in texte and '--add-dir "$RENDUS"' in texte
    assert "^[0-9]{1,9}$" in texte and "^video-[a-z0-9-]{1,40}$" in texte
    assert "nice -n" in texte and "rm -rf shots" in texte
    assert "claude" not in texte.split("rendre)")[1].split(";;")[0].replace(".claude", "")


def test_installation_video():
    script = (RACINE / "scripts" / "08_video.sh").read_text(encoding="utf-8")
    assert "sha256sum -c" in script, "archive Blender vérifiée"
    assert "Bash(ffmpeg *),Bash(ffprobe *)" in script
    # root n'écrit jamais dans les dossiers de codeur : tout passe par c (sudo -u codeur)
    racine = [ligne for ligne in script.splitlines() if not re.match(r"\s*(if )?c ", ligne)]
    assert not [
        ligne
        for ligne in racine
        if re.match(
            r"\s*(rm|mv|cp|tar|chmod|chown|mkdir|ffmpeg)\b.*\$(SKILLS|RENDUS|mesure|essai)", ligne
        )
    ]
    conf = (RACINE / "config" / "video.conf.example").read_text(encoding="utf-8")
    assert 'VIDEO_MOTEUR="cycles"' in conf and "TELEGRAM_MAX_MO=48" in conf
    gitignore = (RACINE / ".gitignore").read_text(encoding="utf-8")
    assert "voix/banque/*" in gitignore
    unite = (RACINE / "systemd" / "agent-executeur.service").read_text(encoding="utf-8")
    assert "MemoryMax=6G" in unite
