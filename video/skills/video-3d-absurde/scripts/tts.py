"""Voix LOCALE + minutage mot à mot : story.json -> voice/NN.wav + voice/timing.json (version VPS).

Synthèse : MOSS-TTS-Nano (commande voix-nano, ONNX sur processeur), qui imite une voix de la BANQUE
($VIDEO_VOIX_DIR/<nom>.wav, extraits préparés sur le PC). Rien ne part sur Internet.
Minutage : MOSS ne donne pas le temps des mots ; faster-whisper le retrouve sur l'audio produit, puis
chaque mot du texte est recalé sur les mots entendus (alignement caractère par caractère).

Usage (lancé par make.py avec le Python de VIDEO_PY, qui contient faster-whisper) :
    python tts.py story.json [--force] [--only 2,5]
    python tts.py --liste          # voix disponibles dans la banque
Une réplique (shot.text) = un fichier. Les répliques déjà synthétisées avec le même texte, la même voix
et la même graine sont gardées (cache), sauf --force / --only.
timing.json : {"fps", "lead", "shots": [{"text", "dur", "words": [[mot, début, fin], …], "start", "frames"}]}
(temps en secondes depuis le début de la réplique ; le plan commence `lead` s avant la voix).
"""
import argparse
import difflib
import json
import math
import os
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

W = Path.cwd()
FPS, LEAD, PAUSE = 30, 0.15, 0.2
VOIX_DIR = Path(os.environ.get("VIDEO_VOIX_DIR", "/usr/local/share/agent-vps/voix"))
VOIX_NANO = os.environ.get("VOIX_NANO", "voix-nano")
WHISPER = os.environ.get("VIDEO_WHISPER", "small")  # nom du modèle ou dossier téléchargé
FILS = int(os.environ.get("VIDEO_FILS", "4") or 4)
_modele = None


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def liste_voix() -> list[tuple[str, str]]:
    """(nom, description) des voix de la banque : <nom>.wav, description en 1re ligne de <nom>.txt."""
    res = []
    for wav in sorted(VOIX_DIR.glob("*.wav")):
        txt = wav.with_suffix(".txt")
        desc = txt.read_text(encoding="utf-8").strip().splitlines()[0] if txt.exists() else ""
        res.append((wav.stem, desc))
    return res


def voix(nom: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}", nom or ""):
        raise SystemExit(f"nom de voix invalide : {nom!r} (voir tts.py --liste)")
    wav = VOIX_DIR / f"{nom}.wav"
    if not wav.exists():
        noms = ", ".join(n for n, _ in liste_voix()) or "aucune"
        raise SystemExit(f"voix inconnue : {nom} (banque {VOIX_DIR} : {noms})")
    return wav


def tempo(rate: str) -> float:
    """« +8% » -> 1.08 (débit appliqué après la synthèse : MOSS n'a pas de réglage de vitesse)."""
    m = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)\s*%\s*", rate or "+0%")
    if not m:
        raise SystemExit(f"rate invalide : {rate!r} (ex. « +8% »)")
    return min(max(1 + float(m.group(1)) / 100, 0.5), 2.0)


# ---------------------------------------------------------------- alignement
def normaliser(mot: str) -> str:
    """Minuscules, sans accents ni ponctuation : « L'Île ! » -> « lile »."""
    return "".join(c for c in unicodedata.normalize("NFKD", mot.lower()) if c.isalnum())


def mots_du_texte(texte: str) -> list[str]:
    """Mots affichés en sous-titres : ponctuation de bord retirée, mots sans lettre ni chiffre ignorés."""
    mots = (re.sub(r"^[^\w]+|[^\w]+$", "", m) for m in texte.split())
    return [m for m in mots if normaliser(m)]


def aligner(mots: list[str], entendus: list[tuple[str, float, float]], dur: float) -> list[list]:
    """Recale chaque mot du texte sur les mots entendus par Whisper ([mot, début, fin], en secondes).

    Les deux suites sont comparées caractère par caractère (sans accents ni ponctuation), ce qui
    supporte les découpages différents (« l'île » contre « l' » + « île ») et les erreurs ponctuelles.
    Un mot sans correspondance est placé entre ses voisins.
    """
    car_t, qui_t = [], []
    for i, m in enumerate(mots):
        for c in normaliser(m):
            car_t.append(c)
            qui_t.append(i)
    car_w, qui_w = [], []
    for j, (m, _, _) in enumerate(entendus):
        for c in normaliser(m):
            car_w.append(c)
            qui_w.append(j)
    deb: list[float | None] = [None] * len(mots)
    fin: list[float | None] = [None] * len(mots)
    sm = difflib.SequenceMatcher(None, "".join(car_t), "".join(car_w), autojunk=False)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            i, (_, s, e) = qui_t[a + k], entendus[qui_w[b + k]]
            deb[i] = s if deb[i] is None else min(deb[i], s)
            fin[i] = e if fin[i] is None else max(fin[i], e)
    # Mots sans correspondance : répartis entre la fin du voisin de gauche et le début de celui de droite.
    i = 0
    while i < len(mots):
        if deb[i] is not None:
            i += 1
            continue
        j = i
        while j < len(mots) and deb[j] is None:
            j += 1
        g = fin[i - 1] if i > 0 else 0.0
        d = deb[j] if j < len(mots) else dur
        pas = max(d - g, 0.0) / (j - i)
        for k in range(i, j):
            deb[k], fin[k] = g + pas * (k - i), g + pas * (k - i + 1)
        i = j
    res, t = [], 0.0
    for m, s, e in zip(mots, deb, fin, strict=True):
        s = max(s, t)  # jamais avant le mot précédent
        e = max(e, s + 0.05)
        res.append([m, round(s, 3), round(e, 3)])
        t = s
    return res


def entendre(wav: Path, texte: str, langue: str) -> list[tuple[str, float, float]]:
    global _modele
    if _modele is None:
        from faster_whisper import WhisperModel

        _modele = WhisperModel(WHISPER, device="cpu", compute_type="int8", cpu_threads=FILS)
    # Décodage par ffmpeg (16 kHz mono) : le décodeur de faster-whisper passe par PyAV, dont les
    # versions récentes refusent l'argument metadata_errors qu'il lui donne.
    import numpy as np

    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "16000",
                           "-f", "f32le", "-"], check=True, capture_output=True).stdout
    audio = np.frombuffer(brut, dtype=np.float32)
    segments, _ = _modele.transcribe(audio, language=langue, word_timestamps=True,
                                     initial_prompt=texte, beam_size=5, vad_filter=False)
    return [(w.word.strip(), w.start, w.end) for s in segments for w in (s.words or [])]


# ---------------------------------------------------------------- synthèse
def synth(texte: str, ref: Path, graine: int, facteur: float, wav: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src, brut = Path(tmp) / "texte.txt", Path(tmp) / "brut.wav"
        src.write_text(texte, encoding="utf-8")
        r = subprocess.run([VOIX_NANO, "--text-file", str(src), "--prompt-speech", str(ref),
                            "--seed", str(graine), "--output", str(brut)], capture_output=True, text=True)
        if r.returncode != 0 or not brut.exists():
            raise SystemExit("échec de la synthèse : " + texte[:60] + "\n" + (r.stderr or r.stdout)[-800:])
        # Débit, puis silence de fin retiré (le début est gardé : les temps des mots en dépendent).
        filtres = (f"atempo={facteur:.3f}," if abs(facteur - 1) > 1e-3 else "") + \
            "areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(brut), "-af", filtres,
                        "-ar", "48000", "-ac", "1", str(wav)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story", nargs="?")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--liste", action="store_true")
    a = ap.parse_args()
    if a.liste or not a.story:
        for nom, desc in liste_voix():
            print(f"{nom:20s} {desc}")
        return
    story = json.loads(Path(a.story).read_text(encoding="utf-8"))
    nom = story.get("voice", "")
    ref = voix(nom)
    rate, graine, langue = story.get("rate", "+0%"), int(story.get("seed", 1234)), story.get("lang", "fr")
    facteur = tempo(rate)
    say = story.get("say", [])
    (W / "voice").mkdir(exist_ok=True)
    tfile = W / "voice" / "timing.json"
    old = json.loads(tfile.read_text(encoding="utf-8"))["shots"] if tfile.exists() else []
    only = {int(x) for x in a.only.split(",") if x}
    empreinte = f"{nom}:{ref.stat().st_size}"
    shots, t = [], 0.0
    for i, shot in enumerate(story["shots"]):
        text = shot["text"]
        spoken = text
        for src, dst in sorted(say, key=lambda p: -len(p[0])):
            spoken = spoken.replace(src, dst)
        wav = W / "voice" / f"{i:02d}.wav"
        key = f"{empreinte}|{rate}|{graine}|{langue}|{spoken}"
        prev = old[i] if i < len(old) else None
        if wav.exists() and prev and prev.get("key") == key and not a.force and (not only or i not in only):
            entry = prev
        else:
            synth(spoken, ref, graine + i, facteur, wav)
            dur = round(duration(wav), 3)
            words = aligner(mots_du_texte(spoken), entendre(wav, spoken, langue), dur)
            entry = {"key": key, "text": text, "dur": dur, "words": words}
            print(f"{i:02d}  {entry['dur']:5.2f} s  {len(words):2d} mots  {text[:60]}", flush=True)
        entry["frames"] = math.ceil((LEAD + entry["dur"] + shot.get("pause", PAUSE)) * FPS)
        entry["start"] = round(t, 4)
        t += entry["frames"] / FPS
        shots.append(entry)
    tfile.write_text(json.dumps({"fps": FPS, "lead": LEAD, "total": round(t, 3), "shots": shots},
                                ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(shots), "plans,", round(t, 1), "s au total")


if __name__ == "__main__":
    main()
