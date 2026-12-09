"""Vidéos 2D : voix Azure et piste son (video.py de la skill), exécuteur multi-parties, bot, scripts."""

from __future__ import annotations

import importlib.util
import io
import json
import re
import sqlite3
import urllib.error
import wave
from array import array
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
SKILL = SKILLS / "video-2d-histoire"


def charger_video():
    spec = importlib.util.spec_from_file_location("video_2d", SKILL / "scripts" / "video.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(
        module
    )  # rien ne s'exécute à l'import ; Playwright n'est importé qu'au rendu
    return module


video = charger_video()


def wav(echantillons: list[int]) -> bytes:
    f = io.BytesIO()
    with wave.open(f, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(video.TAUX)
        w.writeframes(array("h", echantillons).tobytes())
    return f.getvalue()


# ---------------------------------------------------------------- voix Azure
def test_prononciation_les_plus_longs_d_abord():
    dire = [["SNCF", "S N C F"], ["SNCF Connect", "S N C F connecte"]]
    assert video.prononcer("Avec SNCF Connect et la SNCF.", dire) == (
        "Avec S N C F connecte et la S N C F."
    )


def test_ssml_echappe_le_texte_et_valide_voix_et_debit():
    s = video.ssml("Tom & Léa <3", "fr-FR-RemyMultilingualNeural", "+5%")
    assert "Tom &amp; Léa &lt;3" in s and "xml:lang='fr-FR'" in s and "rate='+5%'" in s
    for voix, debit in (("fr-FR-Remy'/><x", "+0%"), ("fr-FR-HenriNeural", "vite")):
        with pytest.raises(SystemExit):
            video.ssml("a", voix, debit)


class FausseReponse:
    def __init__(self, donnees: bytes) -> None:
        self.donnees = donnees

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self) -> bytes:
        return self.donnees


def test_synthese_requete_azure(monkeypatch):
    monkeypatch.setattr(video.time, "sleep", lambda s: None)
    vues = []

    def ouvrir(req, timeout):
        vues.append(req)
        if len(vues) == 1:  # trop de requêtes : on réessaie
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, None)
        return FausseReponse(b"RIFF")

    assert (
        video.synthese("Bonjour.", "fr-FR-HenriNeural", "+0%", "cle", "francecentral", ouvrir)
        == b"RIFF"
    )
    req = vues[-1]
    assert req.full_url == "https://francecentral.tts.speech.microsoft.com/cognitiveservices/v1"
    assert req.get_header("Ocp-apim-subscription-key") == "cle"
    assert req.get_header("Content-type") == "application/ssml+xml"
    assert req.get_header("X-microsoft-outputformat") == "riff-48khz-16bit-mono-pcm"
    assert req.get_header("User-agent")


def test_synthese_erreurs(monkeypatch):
    def refus(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, None)

    with pytest.raises(SystemExit, match="clé"):
        video.synthese("a", "fr-FR-HenriNeural", "+0%", "mauvaise", "francecentral", refus)
    with pytest.raises(SystemExit, match="AZURE_SPEECH_KEY"):
        video.synthese("a", "fr-FR-HenriNeural", "+0%", "", "francecentral", refus)
    with pytest.raises(SystemExit, match="REGION"):
        video.synthese("a", "fr-FR-HenriNeural", "+0%", "cle", "evil.com/x", refus)


def test_rogner_le_silence():
    m = int(0.04 * video.TAUX)
    a = video.lire_wav(wav([0] * 5000 + [1000, -1000] + [5] * 5000))
    r = video.rogner(a)
    assert len(r) == m + 2 + m and r[m] == 1000
    assert len(video.rogner(array("h", [3] * 100))) == 0


def test_piste_place_chaque_phrase():
    p = video.piste(
        [(0.5, array("h", [100, 200])), (1.0, array("h", [32000])), (1.0, array("h", [32000]))], 1.5
    )
    assert len(p) == int(1.5 * video.TAUX)
    i = int(0.5 * video.TAUX)
    assert list(p[i : i + 3]) == [100, 200, 0]
    assert p[video.TAUX] == 32767  # somme écrêtée


def test_enveloppe_de_la_bouche():
    pas = video.TAUX // video.IPS_BOUCHE
    # 10 images de silence puis 10 images de voix forte : la bouche reste fermée puis s'ouvre
    e = video.enveloppe(array("h", [0] * (10 * pas) + [8000, -8000] * (5 * pas)))
    assert len(e) == 20 and e[:10] == [0.0] * 10 and min(e[10:]) == 1.0
    assert video.enveloppe(array("h", [0] * pas)) == [0.0]
    assert video.enveloppe(array("h")) == []


def test_empreinte_change_avec_voix_debit_texte():
    e = video.empreinte("a", "fr-FR-HenriNeural", "+0%")
    assert e != video.empreinte("a", "fr-FR-DeniseNeural", "+0%")
    assert e != video.empreinte("a", "fr-FR-HenriNeural", "+5%")
    assert e != video.empreinte("b", "fr-FR-HenriNeural", "+0%")


# ---------------------------------------------------------------- skill
def test_skill_video_2d():
    assert [d.name for d in SKILLS.iterdir()] == ["video-2d-histoire"], "skills 3D retirées"
    texte = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(r"^name: video-2d-histoire$", texte, re.M)
    assert "allowed-tools" not in texte
    for attendu in ("rendu.json", '"parties"', "partie-1", "60 s", "commun.js", "video.py voix"):
        assert attendu in texte, attendu
    # Vulgarisation scientifique : faits vérifiés et sourcés, style sobre, voix de la consigne.
    for attendu in ("WebSearch", "sources.md", "Rien d'enfantin", "la voix donnée par la consigne"):
        assert attendu in texte, attendu
    page = (SKILL / "assets" / "page.html").read_text(encoding="utf-8")
    places = [page.index(m) for m in ("/*POLICE*/", "/*MOTEUR*/", "/*COMMUN*/", "/*HISTOIRE*/")]
    assert places == sorted(places)
    moteur = (SKILL / "assets" / "moteur.js").read_text(encoding="utf-8")
    assert "DECALAGE_VOIX = 0.15" in moteur and "Math.random" not in moteur
    exemple = (SKILL / "assets" / "exemple" / "histoire.js").read_text(encoding="utf-8")
    assert "HISTOIRE({" in exemple and "Math.random" not in exemple
    assert "visage(" not in exemple and "bulle(" not in exemple, (
        "l'exemple donne le style : sans visage"
    )
    assert (SKILL / "assets" / "fonts" / "Montserrat-Black.ttf").is_file()
    assert (SKILL / "assets" / "fonts" / "OFL.txt").is_file()
    for g in (500, 700, 800):
        assert (SKILL / "assets" / "fonts" / f"FiraSans-{g}.woff2").is_file()
    assert "function presentateur" in moteur and "presentateur" in texte
    poses = json.loads(
        (SKILL / "assets" / "presentateur" / "pres.json").read_text(encoding="utf-8")
    )
    assert set(poses["poses"]) == {"neutre", "ouvert", "index", "explique", "question", "salut"}
    pres = video.presentateur_images()
    assert pres.startswith("window.PRES_IMG = ") and "bouche-ouverte" in pres
    assert "function presentateurImage" in moteur
    assert video.DUREE_MIN == 60


# ---------------------------------------------------------------- exécuteur
class LanceurVideo(FauxLanceur):
    """« Claude » prépare les parties dans rendus/<n°> ; « rendre » produit un MP4 par partie."""

    def __init__(
        self,
        settings,
        rendu_json='{"skill": "video-2d-histoire", "parties": 2}',
        code_rendu=0,
        interruption=None,
    ):
        super().__init__(settings, {"episodes/x/partie-1.js": "HISTOIRE({})"})
        self.rendu_json, self.code_rendu, self.interruption = rendu_json, code_rendu, interruption
        self.rendus: list[int] = []
        self.delai_s = 0.0

    def executer(self, projet, consigne, max_tours, modele, arreter, delai_s):
        self.delai_s = delai_s
        d = self.s.video.rendus / Path(consigne).stem
        for k in (1, 2):
            (d / f"partie-{k}").mkdir(parents=True)
            (d / f"partie-{k}" / "histoire.js").write_text("HISTOIRE({})", encoding="utf-8")
        if self.rendu_json:
            (d / "rendu.json").write_text(self.rendu_json, encoding="utf-8")
        return super().executer(projet, consigne, max_tours, modele, arreter, delai_s)

    def rendre(self, tache, arreter, delai_s):
        self.rendus.append(tache)
        if self.code_rendu == 0 and self.interruption is None:
            for k in (1, 2):
                (self.s.video.rendus / str(tache) / f"partie-{k}" / "video.mp4").write_bytes(
                    f"mp4-{k}".encode()
                )
        return Resultat(self.code_rendu, "", "Chromium a planté", self.interruption)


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
            "parties_max": 3,
            "duree_max_min": 90,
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


def test_video_en_deux_parties(s_video, conn, horloge, gh):
    lanceur = LanceurVideo(s_video)
    id_, t = lancer(s_video, conn, horloge, gh, lanceur)
    assert t["statut"] == "reussie", t["erreur"]
    assert lanceur.rendus == [id_]
    envois = [s_video.video.envois / f"{id_}-{k}.mp4" for k in (1, 2)]
    assert t["video"].splitlines() == [str(p) for p in envois]
    assert [p.read_bytes() for p in envois] == [b"mp4-1", b"mp4-2"]
    assert t["pr_url"]  # le texte de l'histoire est publié comme d'habitude
    assert lanceur.delai_s == 90 * 60  # durée de Claude Code propre aux projets vidéo
    c = lanceur.consigne
    assert f"`{s_video.video.rendus / str(id_)}`" in c and "video-2d-histoire" in c
    assert "Ne lance PAS `video.py rendu`" in c and "3 parties au plus" in c
    assert f"episodes/{id_}/partie-N.js" in c


@pytest.mark.parametrize(
    ("rendu_json", "message"),
    [
        (None, "rendu.json"),
        ('{"skill": "video-2d-histoire", "parties": 4}', "de 1 à 3"),
        ('{"skill": "video-2d-histoire", "parties": "2"}', "entier"),
        ("pas du json", "illisible"),
    ],
)
def test_video_rendu_json_refuse(s_video, conn, horloge, gh, rendu_json, message):
    lanceur = LanceurVideo(s_video, rendu_json=rendu_json)
    _, t = lancer(s_video, conn, horloge, gh, lanceur)
    assert t["statut"] == "echouee" and message in t["erreur"]
    assert lanceur.rendus == [] and t["video"] is None


def test_video_une_partie_par_defaut(s_video, conn, horloge, gh):
    lanceur = LanceurVideo(s_video, rendu_json='{"skill": "video-2d-histoire"}')
    id_, t = lancer(s_video, conn, horloge, gh, lanceur)
    assert t["statut"] == "reussie" and t["video"] == str(s_video.video.envois / f"{id_}-1.mp4")


def test_video_rendu_en_echec(s_video, conn, horloge, gh):
    _, t = lancer(s_video, conn, horloge, gh, LanceurVideo(s_video, code_rendu=2))
    assert t["statut"] == "echouee" and "Chromium a planté" in t["erreur"]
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


def test_notification_avec_plusieurs_videos(settings, conn, horloge):
    conn.execute(
        "INSERT INTO taches (cree_le, projet, titre, consigne, max_tours, statut, nonce, video) "
        "VALUES (?, 'videos', 'Le phare', 'c', 1, 'reussie', 'n', ?)",
        (horloge().isoformat(), "/srv/agent/videos/1-1.mp4\n/srv/agent/videos/1-2.mp4"),
    )
    service = ServiceControle(settings, conn, 42, budget=None, horloge=horloge)  # type: ignore[arg-type]
    (n,) = service.notifications()
    assert n.videos == ["/srv/agent/videos/1-1.mp4", "/srv/agent/videos/1-2.mp4"]


# ---------------------------------------------------------------- voix clonée
def charger_voix_clone():
    spec = importlib.util.spec_from_file_location("voix_clone", SKILL / "scripts" / "voix_clone.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # torch et Chatterbox ne sont importés que dans main()
    return module


def test_voix_clone_verifie_ce_que_whisper_entend():
    vc = charger_voix_clone()
    assert vc.mots("Les vagues, vues : espacées !") == ["l", "vagu", "vu", "espace"]
    texte = "Résultat : du bleu nous arrive de partout dans le ciel."
    assert vc.fidele(texte, "Résultat, du bleu nous arrive de partout dans le ciel.")
    assert vc.fidele(texte, "Résultat, du bleu vous arrive de partout dans le ciel.")  # 1 erreur
    assert not vc.fidele(texte, "Qu'un terminant du bleu nous arrive de partout dans le ciel.")
    assert not vc.fidele(texte, "Résultat, bleu arrive partout le ciel bleu.")
    assert vc.texte_dit(texte) == "Résultat, du bleu nous arrive de partout dans le ciel."


class FaussePage:
    """Page sans navigateur : trois phrases, durée estimée de 61 s."""

    def __init__(self, partie, durees):
        cfg = {"voix": "fr-FR-HenriNeural", "debit": "+0%", "dire": [["ADN", "A D N"]]}
        phrases = [{"texte": t} for t in ("Un.", "L'ADN.", "Trois.")]
        self.info = {"config": cfg, "phrases": phrases, "total": 61.0, "voix_ok": True}

    def fermer(self):
        pass


@pytest.fixture
def voix_clonee(monkeypatch, tmp_path):
    reference = tmp_path / "ref.wav"
    reference.write_bytes(wav([1000] * 100))
    monkeypatch.setattr(video, "Page", FaussePage)
    monkeypatch.setenv("VOIX_MOTEUR", "clone")
    monkeypatch.setenv("VOIX_PY", str(Path(video.sys.executable)))
    monkeypatch.setenv("VOIX_REFERENCE", str(reference))
    dits = []

    def synthese(self, texte):
        dits.append(texte)
        return wav([5000] * video.TAUX)  # une seconde

    monkeypatch.setattr(video.VoixClonee, "synthese", synthese)
    monkeypatch.setattr(video.VoixClonee, "fermer", lambda self: None)
    partie = tmp_path / "partie-1"
    partie.mkdir()
    return partie, reference, dits


def test_voix_clonee_et_son_cache(voix_clonee):
    partie, reference, dits = voix_clonee
    video.cmd_voix(partie)
    assert dits == ["Un.", "L'A D N.", "Trois."]  # « dire » appliqué
    assert json.loads((partie / "voix" / "durees.json").read_text()) == [1.0, 1.0, 1.0]
    assert len(json.loads((partie / "voix" / "bouche.json").read_text())) == 3
    video.cmd_voix(partie)
    assert len(dits) == 3, "rien n'est refait si le texte et la voix n'ont pas changé"
    reference.write_bytes(wav([2000] * 100))  # nouvel extrait : tout est refait
    video.cmd_voix(partie)
    assert len(dits) == 6


def test_voix_clonee_au_rendu_ne_synthetise_rien(voix_clonee, monkeypatch, capsys):
    partie, _, dits = voix_clonee
    monkeypatch.setenv("VOIX_MOTEUR", "clone-au-rendu")
    video.cmd_voix(partie)
    assert dits == [] and not (partie / "voix").exists()
    assert "faite au rendu final" in capsys.readouterr().out
    monkeypatch.setenv("VOIX_MOTEUR", "autre")
    with pytest.raises(video.ErreurVideo):
        video.cmd_voix(partie)


def test_voix_clonee_sans_installation(voix_clonee, monkeypatch, tmp_path):
    partie, _, _ = voix_clonee
    monkeypatch.setenv("VOIX_REFERENCE", str(tmp_path / "absent.wav"))
    with pytest.raises(video.ErreurVideo, match="extrait"):
        video.cmd_voix(partie)
    monkeypatch.setenv("VOIX_PY", "")
    with pytest.raises(video.ErreurVideo, match="VOIX_PY"):
        video.cmd_voix(partie)


# ---------------------------------------------------------------- scripts
def test_lanceur_rendre():
    texte = (RACINE / "claude" / "agent-codeur").read_text(encoding="utf-8")
    assert "rendre)" in texte and '--add-dir "$RENDUS"' in texte
    assert "^[0-9]{1,9}$" in texte and "^video-[a-z0-9-]{1,40}$" in texte and "^[1-9]$" in texte
    bloc = texte.split("rendre)")[1].split(";;")[0]
    assert "partie-$k" in bloc and "nice -n" in bloc and "alleger" in bloc
    assert "claude" not in bloc.replace(".claude", "")
    assert "voix_azure" not in bloc, "le rendu final n'a pas besoin de la clé Azure"
    # voix clonée : calculée au rendu (avant « rendu »), jamais pendant le travail de Claude Code
    assert bloc.index('"$script" voix "$p"') < bloc.index('"$script" rendu "$p"')
    executer = texte.split("executer)")[1].split(";;")[0]
    assert "VOIX_MOTEUR=clone-au-rendu" in executer and "env_voix_rendu" not in executer
    for ancien in ("blender", "voix-nano", "whisper", "VIDEO_ECHELLE"):
        assert ancien not in texte.lower(), ancien


def test_installation_video():
    script = (RACINE / "scripts" / "08_video.sh").read_text(encoding="utf-8")
    assert not (RACINE / "scripts" / "07_voix.sh").exists()
    for retire in ("/opt/blender", "/usr/local/bin/video-blender", "/opt/moss-tts-nano",
                   "/usr/local/bin/voix-nano", "/usr/local/share/agent-vps/voix", "video-3d-*",
                   "apt-get purge -y xvfb"):  # fmt: skip
        assert retire in script, retire
    assert "playwright==$PLAYWRIGHT_VERSION" in script and "install --only-shell chromium" in script
    assert "install -o root -g codeur -m 640" in script and "chmod 640" in script
    assert "Bash(ffmpeg *),Bash(ffprobe *)" in script
    # root n'écrit jamais dans les dossiers de codeur : tout passe par c (sudo -u codeur)
    racine = [ligne for ligne in script.splitlines() if not re.match(r"\s*(if )?c ", ligne)]
    assert not [
        ligne
        for ligne in racine
        if re.match(
            r"\s*(rm|mv|cp|tar|chmod|chown|mkdir|sed|ffmpeg)\b.*\$(SKILLS|RENDUS|essai)", ligne
        )
    ]
    # la clé Azure n'est jamais passée en argument (visible dans ps)
    assert "AZURE_SPEECH_KEY=" not in script
    conf = (RACINE / "config" / "video.conf.example").read_text(encoding="utf-8")
    assert (
        re.search(r'^PLAYWRIGHT_VERSION="\d+\.\d+\.\d+"$', conf, re.M)
        and "TELEGRAM_MAX_MO=48" in conf
    )
    assert 'VOIX_MOTEUR="azure"' in conf and re.search(
        r'^CHATTERBOX_REVISION="[0-9a-f]{40}"$', conf, re.M
    )
    assert "https://download.pytorch.org/whl/cpu" in script and "video/voix-clone.txt" in script
    assert 'chown root:codeur "$VOIX_REFERENCE"' in script and "MemoryMax" in script
    paquets = (RACINE / "video" / "voix-clone.txt").read_text(encoding="utf-8")
    assert "chatterbox-tts==0.1.7" in paquets and "faster-whisper==1.2.1" in paquets
    assert not re.search(r"^(torch|torchaudio|truststore)==", paquets, re.M)
    gitignore = (RACINE / ".gitignore").read_text(encoding="utf-8")
    assert "voix/" in gitignore and "videos/" in gitignore
    deploiement = (RACINE / "pc" / "deploiement.ps1").read_text(encoding="utf-8")
    assert "-Voix" not in deploiement and "agent-vps-voix" not in deploiement
