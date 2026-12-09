"""Voix clonée du créateur (Chatterbox multilingue, MIT), vérifiée par Whisper (faster-whisper, MIT).

Processus lancé par video.py (commande « voix » quand VOIX_MOTEUR=clone), avec le Python de la voix
(VOIX_PY). Charge les modèles une fois, écrit « pret », puis lit une ligne JSON {"texte", "sortie"} par
phrase, écrit le WAV (24 kHz) et répond « ok ». Aucun accès au réseau : modèles locaux.

    python voix_clone.py --reference ref.wav --modeles /opt/agent-vps-voix/modeles --fils 4

Chatterbox se trompe parfois (mot ajouté, début dans une autre langue, pauses) : chaque phrase est
réécoutée par Whisper et refaite avec une autre graine, jusqu'à TIRAGES_MAX fois ; le meilleur tirage
est gardé. Clics et souffles de fin sont retirés.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata

TIRAGES_MAX = 5
CAR_PAR_S_MIN = (
    11  # voix brute du créateur : ~16 car./s ; en dessous, Chatterbox a ajouté pauses ou mots
)


def mots(texte: str) -> list[str]:
    """Mots sans accents ni ponctuation, terminaisons muettes retirées (« vues » = « vue » = « vu »)."""
    t = unicodedata.normalize("NFD", texte.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return [re.sub(r"e?s?$", "", m) or m for m in re.findall(r"[a-z0-9]+", t)]


def erreurs(texte: str, entendu: str) -> tuple[int, bool]:
    """Mots remplacés, ajoutés ou manquants entre le texte et ce que Whisper a entendu ; début faux."""
    a, b = mots(texte), mots(entendu)
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    n = sum(max(i2 - i1, j2 - j1) for op, i1, i2, j1, j2 in ops if op != "equal")
    return n, not a or not b or a[0] != b[0]


def fidele(texte: str, entendu: str) -> bool:
    """Phrase acceptée : premier mot juste, et 1 erreur au plus (8 % des mots d'une longue phrase)."""
    n, debut_faux = erreurs(texte, entendu)
    return not debut_faux and n <= max(1, int(0.08 * len(mots(texte))))


def texte_dit(texte: str) -> str:
    """Les deux-points (« Résultat : ») font parfois dérailler Chatterbox : une virgule suffit."""
    return re.sub(r"\s*:\s*", ", ", texte)


def couper_bruit_final(wav, sr: int, silence: float = 0.08, reste_max: float = 0.8):
    """Retire un « clac » bref qui suit parfois la phrase après un silence total (tranches de 10 ms)."""
    pas = int(0.01 * sr)
    x = wav[0]
    rms = [float(x[k : k + pas].pow(2).mean().sqrt()) for k in range(0, len(x), pas)]
    calme, coupe = 0, None
    for k in range(max(0, len(rms) - 100), len(rms)):
        calme = calme + 1 if rms[k] < 0.001 else 0
        if calme * 0.01 >= silence:
            coupe = k - calme + 1
    if coupe is not None and (len(rms) - coupe) * 0.01 < reste_max and coupe * 0.01 > 0.5:
        return wav[:, : coupe * pas]
    return wav


def couper_traine(wav, sr: int, seuil: float = 0.02, duree_parole: float = 0.2, marge: float = 0.2):
    """Coupe ce qui traîne après le dernier passage de parole d'au moins `duree_parole` s (souffle)."""
    pas = int(0.05 * sr)
    x = wav[0]
    f = [float(x[k : k + pas].pow(2).mean().sqrt()) > seuil for k in range(0, len(x), pas)]
    f = [f[k] or (0 < k < len(f) - 1 and f[k - 1] and f[k + 1]) for k in range(len(f))]
    fin, suite = None, 0
    for k, v in enumerate(f):
        suite = suite + 1 if v else 0
        if suite * 0.05 >= duree_parole:
            fin = k + 1
    if fin is None:
        return wav
    return wav[:, : min(len(x), fin * pas + int(marge * sr))]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference", required=True)
    ap.add_argument("--modeles", required=True)
    ap.add_argument("--fils", type=int, default=4)
    a = ap.parse_args()
    # Les bibliothèques écrivent sur la sortie standard : elle est réservée au dialogue avec video.py.
    canal, sys.stdout = sys.stdout, sys.stderr

    import torch
    import torchaudio as ta
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel

    torch.set_num_threads(a.fils)
    modele = ChatterboxMultilingualTTS.from_local(f"{a.modeles}/chatterbox", "cpu")
    oreille = WhisperModel(
        f"{a.modeles}/whisper-small", device="cpu", compute_type="int8", cpu_threads=a.fils
    )
    sr = modele.sr
    print("pret", file=canal, flush=True)
    for ligne in sys.stdin:
        d = json.loads(ligne)
        meilleur = None
        for graine in range(TIRAGES_MAX):
            torch.manual_seed(graine)  # tirage reproductible
            brut = modele.generate(
                texte_dit(d["texte"]), language_id="fr", audio_prompt_path=a.reference
            )
            wav = couper_traine(couper_bruit_final(brut, sr), sr)
            debit = len(d["texte"]) / (wav.shape[1] / sr)
            seize = ta.functional.resample(wav, sr, 16000)[0].numpy()  # Whisper : 16 kHz
            segments, _ = oreille.transcribe(seize, language="fr", beam_size=5)
            entendu = " ".join(s.text.strip() for s in segments)
            n, debut_faux = erreurs(d["texte"], entendu)
            bon = fidele(d["texte"], entendu) and debit >= CAR_PAR_S_MIN
            score = -n - 3 * debut_faux - 3 * (debit < CAR_PAR_S_MIN)
            print(f"  tirage {graine} : {debit:.1f} car./s, {n} erreur(s) : {entendu}", flush=True)
            if meilleur is None or score > meilleur[0]:
                meilleur = (score, wav)
            if bon:
                break
        else:
            print(f"  ATTENTION : aucun tirage fidèle, le meilleur est gardé : {d['texte']}")
        ta.save(d["sortie"], meilleur[1], sr)
        print("ok", file=canal, flush=True)


if __name__ == "__main__":
    main()
