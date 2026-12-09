"""Vidéos 2D racontées (skill video-2d-histoire) : voix, images de contrôle, rendu final.

Usage (une partie = un dossier qui contient histoire.js, ex. /home/codeur/rendus/12/partie-1) :
    python3 video.py voix   <partie>                  voix de chaque phrase (Azure, cache) -> voix/
    python3 video.py images <partie> [--phrases 0,3]  une image par phrase -> images/, planche.jpg
    python3 video.py rendu  <partie> [--fps 30]       video.mp4 (au moins DUREE_MIN secondes)

La page (assets/page.html + moteur.js + histoire.js) est rendue image par image par Chromium sans
écran (Playwright), sans accès au réseau. Voix, selon VOIX_MOTEUR (posé par le lanceur sur le VPS) :
- « azure » (défaut) : API REST de synthèse vocale d'Azure, clé et région dans AZURE_SPEECH_KEY et
  AZURE_SPEECH_REGION ;
- « clone » : voix clonée du créateur, calculée sur place par voix_clone.py (Chatterbox) avec le Python
  VOIX_PY, l'extrait VOIX_REFERENCE et les modèles de VOIX_MODELES ; plusieurs minutes par phrase ;
- « clone-au-rendu » : pendant le travail de Claude, rien n'est synthétisé (durées estimées) ; la voix
  clonée est faite au rendu final.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from array import array
from pathlib import Path
from xml.sax.saxutils import escape

SKILL = Path(__file__).resolve().parents[1]
ASSETS = SKILL / "assets"
DUREE_MIN = 60.0  # secondes : une partie plus courte est refusée au rendu
TAUX = 48000  # Azure : riff-48khz-16bit-mono-pcm
FORMAT_AZURE = "riff-48khz-16bit-mono-pcm"
VOIX_VALIDE = re.compile(r"[a-z]{2}-[A-Z]{2}-[A-Za-z]+Neural")
DEBIT_VALIDE = re.compile(r"[+-]\d{1,2}%")
REGION_VALIDE = re.compile(r"[a-z0-9]{2,30}")
IPS_BOUCHE = 30  # valeurs de volume par seconde pour la bouche du présentateur
SEUIL_SILENCE = (
    300  # amplitude (sur 32 767) sous laquelle le début et la fin d'une phrase sont coupés
)


class ErreurVideo(SystemExit):
    """Erreur expliquée à Claude (message en français, code de sortie 1)."""

    def __init__(self, message: str) -> None:
        super().__init__(f"video.py : {message}")


# ------------------------------------------------------------------ voix (Azure)
def prononcer(texte: str, dire: list[list[str]]) -> str:
    """Remplacements de prononciation [["écrit", "à dire"], ...], les plus longs d'abord."""
    for ecrit, dit in sorted(dire, key=lambda p: -len(p[0])):
        texte = texte.replace(ecrit, dit)
    return texte


def ssml(texte: str, voix: str, debit: str) -> str:
    if not VOIX_VALIDE.fullmatch(voix):
        raise ErreurVideo(f"voix invalide : {voix!r} (ex. fr-FR-RemyMultilingualNeural)")
    if not DEBIT_VALIDE.fullmatch(debit):
        raise ErreurVideo(f"débit invalide : {debit!r} (ex. +0%, -5%, +8%)")
    langue = voix[:5]
    return (
        f"<speak version='1.0' xml:lang='{langue}'><voice name='{voix}'>"
        f"<prosody rate='{debit}'>{escape(texte)}</prosody></voice></speak>"
    )


def synthese(texte: str, voix: str, debit: str, cle: str, region: str, ouvrir=None) -> bytes:
    """Un appel à l'API REST d'Azure ; renvoie un WAV 48 kHz mono 16 bits. Réessaie 429 et 5xx."""
    if not cle:
        raise ErreurVideo(
            "AZURE_SPEECH_KEY vide : clé Azure absente (/etc/agent-vps/azure-voix.env)"
        )
    if not REGION_VALIDE.fullmatch(region):
        raise ErreurVideo(f"AZURE_SPEECH_REGION invalide : {region!r} (ex. francecentral)")
    ouvrir = ouvrir or urllib.request.urlopen
    req = urllib.request.Request(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml(texte, voix, debit).encode("utf-8"),
        headers={
            "Ocp-Apim-Subscription-Key": cle,
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": FORMAT_AZURE,
            "User-Agent": "agent-vps-video",
        },
        method="POST",
    )
    for essai in range(4):
        try:
            with ouvrir(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise ErreurVideo(f"Azure refuse la clé ({e.code}) : clé ou région fausse") from e
            if e.code == 400:
                raise ErreurVideo(f"Azure refuse la demande (400) : voix {voix} inconnue ?") from e
            if (e.code != 429 and e.code < 500) or essai == 3:
                raise ErreurVideo(f"Azure : erreur {e.code} ({e.reason})") from e
        except urllib.error.URLError as e:
            if essai == 3:
                raise ErreurVideo(f"Azure injoignable : {e.reason}") from e
        time.sleep(2 + 4 * essai)
    raise AssertionError("inatteignable")


def lire_wav(donnees: bytes) -> array:
    with wave.open(io.BytesIO(donnees)) as w:
        if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, TAUX):
            raise ErreurVideo("format audio inattendu (48 kHz mono 16 bits attendu)")
        a = array("h")
        a.frombytes(w.readframes(w.getnframes()))
    if sys.byteorder == "big":
        a.byteswap()
    return a


def ecrire_wav(chemin: Path, a: array) -> None:
    b = array("h", a)
    if sys.byteorder == "big":
        b.byteswap()
    with wave.open(str(chemin), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAUX)
        w.writeframes(b.tobytes())


def rogner(a: array, marge_s: float = 0.04) -> array:
    """Retire le silence du début et de la fin (la durée mesurée cale l'animation)."""
    debut = next((i for i, x in enumerate(a) if abs(x) > SEUIL_SILENCE), None)
    if debut is None:
        return array("h")
    fin = next(i for i in range(len(a) - 1, -1, -1) if abs(a[i]) > SEUIL_SILENCE)
    m = int(marge_s * TAUX)
    return a[max(0, debut - m) : min(len(a), fin + 1 + m)]


def piste(segments: list[tuple[float, array]], total_s: float) -> array:
    """Une piste de total_s secondes, chaque phrase posée à son instant (en secondes)."""
    n = math.ceil(total_s * TAUX)
    sortie = array("h", bytes(2 * n))
    for debut, a in segments:
        i0 = round(debut * TAUX)
        for k, x in enumerate(a[: max(0, n - i0)]):
            sortie[i0 + k] = max(-32768, min(32767, sortie[i0 + k] + x))
    return sortie


def empreinte(texte: str, voix: str, debit: str) -> str:
    return hashlib.sha256(f"{voix}|{debit}|{texte}".encode()).hexdigest()[:16]


# ------------------------------------------------------------------ voix clonée (Chatterbox)
# Après Chatterbox : 15 % plus rapide (même hauteur), un peu plus clair, clics retirés, fondus de 10 à
# 30 ms ; converti en WAV 48 kHz mono 16 bits, comme Azure.
TRAITEMENT_CLONE = (
    "atempo=1.15,equalizer=f=250:t=o:w=1.2:g=-2,equalizer=f=3000:t=o:w=1.5:g=2.5,highshelf=f=6500:g=2.5,"
    "adeclick,afade=t=in:d=0.01,areverse,afade=t=in:d=0.03,areverse"
)


class VoixClonee:
    """Processus voix_clone.py, lancé à la première phrase à synthétiser (les modèles sont lourds)."""

    def __init__(self, dossier: Path) -> None:
        self.dossier = dossier
        self.py = os.environ.get("VOIX_PY", "")
        self.reference = Path(os.environ.get("VOIX_REFERENCE", ""))
        self.modeles = os.environ.get("VOIX_MODELES", "")
        if not (self.py and Path(self.py).is_file()):
            raise ErreurVideo("VOIX_PY absent : voix clonée non installée (scripts/08_video.sh)")
        if not self.reference.is_file():
            raise ErreurVideo(f"extrait de la voix absent : {self.reference}")
        self.proc: subprocess.Popen | None = None

    def nom(self) -> str:
        """Identité de la voix pour le cache : extrait et traitement (un changement refait tout)."""
        h = hashlib.sha256(self.reference.read_bytes() + TRAITEMENT_CLONE.encode()).hexdigest()
        return f"clone-{h[:12]}"

    def _ligne(self) -> str:
        assert self.proc is not None and self.proc.stdout is not None
        ligne = self.proc.stdout.readline()
        if not ligne:
            code = self.proc.wait()
            cause = (
                "tuée : mémoire insuffisante ? (dmesg, MemoryMax)"
                if code == -9
                else "voir ci-dessus"
            )
            raise ErreurVideo(f"voix clonée arrêtée (code {code}) : {cause}")
        return ligne.strip()

    def synthese(self, texte: str) -> bytes:
        if self.proc is None:
            env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TQDM_DISABLE="1")
            # librosa compile avec numba, qui garde ses caches à côté du paquet (en lecture seule)
            env.setdefault("NUMBA_CACHE_DIR", str(Path.home() / ".cache" / "numba"))
            self.proc = subprocess.Popen(
                [self.py, str(Path(__file__).with_name("voix_clone.py")),
                 "--reference", str(self.reference), "--modeles", self.modeles,
                 "--fils", os.environ.get("VIDEO_FILS", "4")],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env,
            )  # fmt: skip
            if self._ligne() != "pret":
                raise ErreurVideo("voix clonée : démarrage inattendu")
        assert self.proc.stdin is not None
        brut = self.dossier / "brut.wav"
        self.proc.stdin.write(json.dumps({"texte": texte, "sortie": str(brut)}) + "\n")
        self.proc.stdin.flush()
        if self._ligne() != "ok":
            raise ErreurVideo("voix clonée : réponse inattendue")
        wav = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(brut), "-af", TRAITEMENT_CLONE,
             "-ac", "1", "-ar", str(TAUX), "-f", "wav", "-"],
            capture_output=True, check=True,
        ).stdout  # fmt: skip
        brut.unlink()
        return wav

    def fermer(self) -> None:
        if self.proc is not None:
            assert self.proc.stdin is not None
            self.proc.stdin.close()
            self.proc.wait()
            self.proc = None


# ------------------------------------------------------------------ page et navigateur
def presentateur_images() -> str:
    """window.PRES_IMG si assets/presentateur/pres.json existe : poses et bouches en data: (PNG)."""
    dossier = ASSETS / "presentateur"
    if not (dossier / "pres.json").is_file():
        return ""
    p = json.loads((dossier / "pres.json").read_text(encoding="utf-8"))
    noms = [f"pose-{n}" for n in p["poses"]] + ["bouche-fermee", "bouche-ouverte"]
    p["images"] = {
        n.removeprefix("pose-"): "data:image/png;base64,"
        + base64.b64encode((dossier / f"{n}.png").read_bytes()).decode()
        for n in noms
    }
    return f"window.PRES_IMG = {json.dumps(p)};\n"


def assembler(partie: Path) -> Path:
    histoire = partie / "histoire.js"
    if not histoire.is_file():
        raise ErreurVideo(f"{histoire} absent")
    polices = [
        f'@font-face{{font-family:"Fira Sans";font-weight:{g};src:url(data:font/woff2;base64,'
        f"{base64.b64encode((ASSETS / 'fonts' / f'FiraSans-{g}.woff2').read_bytes()).decode()})}}"
        for g in (500, 700, 800)
    ]
    # Montserrat : secours pour les symboles absents de Fira Sans (₂, ⁴, →, ≈, √)
    secours = base64.b64encode((ASSETS / "fonts" / "Montserrat-Black.ttf").read_bytes()).decode()
    polices.append(f'@font-face{{font-family:"Titre";src:url(data:font/ttf;base64,{secours})}}')
    html = (ASSETS / "page.html").read_text(encoding="utf-8")
    commun = (
        partie.parent / "commun.js"
    )  # personnages et décors partagés par les parties d'une série
    morceaux = {
        "/*POLICE*/": "\n".join(polices),
        "/*MOTEUR*/": presentateur_images() + (ASSETS / "moteur.js").read_text(encoding="utf-8"),
        "/*COMMUN*/": commun.read_text(encoding="utf-8") if commun.is_file() else "",
        "/*HISTOIRE*/": histoire.read_text(encoding="utf-8"),
    }
    for cle, valeur in morceaux.items():
        html = html.replace(cle, valeur.replace("</script", "<\\/script"), 1)
    sortie = partie / "page.html"
    sortie.write_text(html, encoding="utf-8")
    return sortie


def lire_durees(partie: Path) -> list[float] | None:
    f = partie / "voix" / "durees.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def enveloppe(a: array, fps: int = IPS_BOUCHE) -> list[float]:
    """Volume de la voix image par image (0 à 1), pour ouvrir la bouche du présentateur."""
    pas = TAUX // fps
    rms = [
        math.sqrt(sum(x * x for x in a[k : k + pas]) / max(1, len(a[k : k + pas])))
        for k in range(0, len(a), pas)
    ]
    ref = sorted(rms)[int(len(rms) * 0.95)] if rms else 0
    return [round(min(1.0, v / ref), 2) if ref > 0 else 0.0 for v in rms]


class Page:
    """Chromium sans écran sur page.html ; toute requête hors du fichier local est bloquée."""

    def __init__(self, partie: Path, durees: list[float] | None) -> None:
        from playwright.sync_api import sync_playwright

        self.pw = sync_playwright().start()
        self.nav = self.pw.chromium.launch(
            args=["--disable-dev-shm-usage", "--force-color-profile=srgb", "--hide-scrollbars"]
        )
        ctx = self.nav.new_context(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        ctx.route(
            "**/*",
            lambda r: r.continue_() if r.request.url.startswith(("file:", "data:")) else r.abort(),
        )
        if durees is not None:
            ctx.add_init_script(f"window.VOIX = {json.dumps(durees)};")
            bouche = partie / "voix" / "bouche.json"
            if bouche.is_file():
                ctx.add_init_script(f"window.BOUCHE = {bouche.read_text(encoding='utf-8')};")
        self.page = ctx.new_page()
        erreurs: list[str] = []
        self.page.on("pageerror", lambda e: erreurs.append(str(e)))
        self.page.on("console", lambda m: erreurs.append(m.text) if m.type == "error" else None)
        self.page.goto(assembler(partie).as_uri() + "?capture", wait_until="load")
        self.page.evaluate("document.fonts.ready")
        if erreurs or not self.page.evaluate("typeof window.renderAt === 'function'"):
            self.fermer()
            raise ErreurVideo("erreur JavaScript dans histoire.js :\n" + "\n".join(erreurs[:5]))
        self.info = self.page.evaluate(
            "() => ({total: TOTAL, decalage: DECALAGE_VOIX, voix_ok: VOIX_UTILISEE, phrases: PHRASES,"
            " config: CONFIG})"
        )

    def image(self, t: float, chemin: Path | None = None) -> bytes:
        from playwright.sync_api import Error

        try:
            self.page.evaluate("t => renderAt(t)", t)
        except Error as e:  # erreur dans une fonction de mise à jour de histoire.js
            lignes = str(e).splitlines()
            raise ErreurVideo(
                f"erreur JavaScript à t = {t:.2f} s (ligne de page.html) :\n"
                + "\n".join(lignes[:3])
            ) from None
        return self.page.screenshot(type="jpeg", quality=92, path=chemin)

    def fermer(self) -> None:
        self.nav.close()
        self.pw.stop()


def duree_affichee(total: float) -> str:
    return f"{int(total // 60)} min {total % 60:04.1f} s"


# ------------------------------------------------------------------ commandes
def cmd_voix(partie: Path) -> None:
    p = Page(partie, None)
    info = p.info
    p.fermer()
    cfg = info["config"]
    moteur = os.environ.get("VOIX_MOTEUR", "azure")
    if moteur == "clone-au-rendu":
        total = info["total"]
        print(
            f"Voix clonée : faite au rendu final (plusieurs minutes par phrase). Durée estimée de "
            f"la partie : {duree_affichee(total)}. Les images de contrôle utilisent ces estimations."
        )
        if total < DUREE_MIN:
            print(f"ATTENTION : moins de {DUREE_MIN:.0f} s : ajoute des phrases ou des scènes.")
        return
    if moteur not in ("azure", "clone"):
        raise ErreurVideo(f"VOIX_MOTEUR inconnu : {moteur!r}")
    cle = os.environ.get("AZURE_SPEECH_KEY", "")
    region = os.environ.get("AZURE_SPEECH_REGION", "")
    dossier = partie / "voix"
    dossier.mkdir(exist_ok=True)
    clone = VoixClonee(dossier) if moteur == "clone" else None
    try:
        durees, bouche = voix_phrases(info, cfg, dossier, clone, cle, region)
    finally:
        if clone is not None:
            clone.fermer()
    (dossier / "durees.json").write_text(json.dumps(durees), encoding="utf-8")
    (dossier / "bouche.json").write_text(json.dumps(bouche), encoding="utf-8")
    p = Page(partie, durees)
    total = p.info["total"]
    p.fermer()
    print(f"{len(durees)} phrases ; durée de la partie : {duree_affichee(total)}")
    if total < DUREE_MIN:
        print(f"ATTENTION : moins de {DUREE_MIN:.0f} s : ajoute des phrases ou des scènes.")


def voix_phrases(info, cfg, dossier: Path, clone, cle: str, region: str):
    """WAV de chaque phrase (cache voix/index.json), durées et volume image par image (bouche)."""
    fichier_index = dossier / "index.json"
    index = json.loads(fichier_index.read_text()) if fichier_index.is_file() else {}
    durees, bouche = [], []
    nom = clone.nom() if clone else None
    for i, ph in enumerate(info["phrases"]):
        texte = prononcer(ph["texte"], cfg["dire"])
        h = empreinte(texte, nom, "") if clone else empreinte(texte, cfg["voix"], cfg["debit"])
        wav = dossier / f"{i:02d}.wav"
        if index.get(str(i)) != h or not wav.is_file():
            if clone:
                a = rogner(lire_wav(clone.synthese(texte)))
            else:
                a = rogner(lire_wav(synthese(texte, cfg["voix"], cfg["debit"], cle, region)))
            if not a:
                raise ErreurVideo(f"phrase {i} : la synthèse a renvoyé un silence")
            ecrire_wav(wav, a)
            index[str(i)] = h
            fichier_index.write_text(json.dumps(index), encoding="utf-8")
        with wave.open(str(wav)) as w:
            durees.append(round(w.getnframes() / TAUX, 3))
        bouche.append(enveloppe(lire_wav(wav.read_bytes())))
        print(f"{i:02d}  {durees[-1]:5.2f} s  {ph['texte'][:70]}", flush=True)
    return durees, bouche


def cmd_images(partie: Path, choix: list[int]) -> None:
    durees = lire_durees(partie)
    p = Page(partie, durees)
    if durees is not None and not p.info["voix_ok"]:
        print(
            "ATTENTION : voix/durees.json ne correspond plus aux phrases (durées estimées) : relance « voix »."
        )
        durees = None
    try:
        phrases = p.info["phrases"]
        (partie / "images").mkdir(exist_ok=True)
        for i, ph in enumerate(phrases):
            if choix and i not in choix:
                continue
            # fin de la phrase : tout ce qu'elle annonce est apparu
            p.image(
                ph["s"] + p.info["decalage"] + ph["v"] * 0.92, partie / "images" / f"p{i:02d}.jpg"
            )
        total = p.info["total"]
    finally:
        p.fermer()
    n = len(phrases)
    planche = partie / "planche.jpg"
    if all((partie / "images" / f"p{i:02d}.jpg").is_file() for i in range(n)):
        cols = min(6, n)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-start_number", "0", "-i", str(partie / "images" / "p%02d.jpg"),
             "-vf", f"scale=180:-1,tile={cols}x{math.ceil(n / cols)}:padding=4:color=white",
             "-frames:v", "1", str(planche)],
            check=True,
        )  # fmt: skip
        print(f"planche : {planche}")
    print(
        f"{n} phrases ; durée {'estimée' if durees is None else 'de la partie'} : {duree_affichee(total)}"
    )
    if total < DUREE_MIN:
        print(f"ATTENTION : moins de {DUREE_MIN:.0f} s : le rendu sera refusé.")


def cmd_rendu(partie: Path, fps: int) -> None:
    durees = lire_durees(partie)
    p = Page(partie, durees)
    try:
        phrases, total = p.info["phrases"], p.info["total"]
        if durees is None or not p.info["voix_ok"]:
            raise ErreurVideo("voix absentes ou périmées : lance d'abord « video.py voix »")
        if total < DUREE_MIN:
            raise ErreurVideo(f"partie trop courte ({total:.1f} s, {DUREE_MIN:.0f} s au moins)")
        muette = partie / "muette.mp4"
        fils = os.environ.get("VIDEO_FILS", "0")
        ff = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg",
             "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
             "-threads", fils, str(muette)],
            stdin=subprocess.PIPE,
        )  # fmt: skip
        assert ff.stdin is not None
        n, debut = math.ceil(total * fps), time.monotonic()
        for k in range(n):
            ff.stdin.write(p.image(k / fps))
            if k % 600 == 0:
                print(f"image {k}/{n} ({time.monotonic() - debut:.0f} s)", flush=True)
        ff.stdin.close()
        if ff.wait() != 0:
            raise ErreurVideo("ffmpeg a échoué (vidéo muette)")
    finally:
        p.fermer()
    segments = [
        (ph["s"] + p.info["decalage"], lire_wav((partie / "voix" / f"{i:02d}.wav").read_bytes()))
        for i, ph in enumerate(phrases)
    ]
    voix = partie / "voix.wav"
    ecrire_wav(voix, piste(segments, total))
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(muette), "-i", str(voix),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-ar", "48000", "-shortest",
         "-movflags", "+faststart", str(partie / "video.mp4")],
        check=True,
    )  # fmt: skip
    muette.unlink()
    voix.unlink()
    print(f"vidéo prête : {partie / 'video.mp4'} ({duree_affichee(total)})")


def python_video() -> None:
    """Relance ce script avec le Python qui contient Playwright (VIDEO_PY, posé par le lanceur)."""
    try:
        import playwright  # noqa: F401
    except ImportError:
        py = os.environ.get("VIDEO_PY", "")
        if py and Path(py).is_file() and Path(sys.executable).resolve() != Path(py).resolve():
            os.execv(py, [py, __file__, *sys.argv[1:]])
        raise ErreurVideo(
            "Playwright introuvable (VIDEO_PY absent : lance scripts/08_video.sh)"
        ) from None


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("commande", choices=["voix", "images", "rendu"])
    ap.add_argument("partie", type=Path)
    ap.add_argument("--phrases", default="", help="images : numéros des phrases (ex. 0,3,8)")
    ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()
    partie = a.partie.resolve()
    if not partie.is_dir():
        raise ErreurVideo(f"dossier absent : {partie}")
    python_video()
    if a.commande == "voix":
        cmd_voix(partie)
    elif a.commande == "images":
        cmd_images(partie, [int(x) for x in a.phrases.split(",") if x.strip()])
    else:
        cmd_rendu(partie, a.fps)


if __name__ == "__main__":
    main()
