"""Chaîne complète : voix -> rendu 3D -> montage, dans le dossier de travail (--dir, sinon le dossier courant).

    python3 make.py story.json sortie.mp4 [--dir /home/codeur/rendus/12] [--preview] [--stills]
                    [--only 1,3] [--music fond.mp3] [--engine eevee|cycles] [--py …] [--blender …]

--dir     : dossier de travail ; story.json et sortie.mp4 relatifs à lui (sur le VPS, Claude Code ne
            peut pas faire `cd`).
--stills  : voix + une image par plan dans stills/ (rapide, pour vérifier les cadrages) ; pas de vidéo.
--preview : rendu à 50 % et 8 échantillons (environ 4x plus rapide) pour valider le rythme.
--only    : ne re-rend que ces plans (les autres images déjà rendues sont réutilisées au montage).
Sur le VPS, agent-codeur fournit VIDEO_PY (Python avec faster-whisper), BLENDER, VIDEO_MOTEUR,
VIDEO_FILS et VIDEO_VOIX_DIR (banque de voix), ainsi que les réglages du rendu final (sans carte
graphique, il faut alléger le calcul) : VIDEO_ECHELLE (% de 1080x1920, image agrandie au montage),
VIDEO_ECHANTILLONS et VIDEO_PAS (une image rendue sur VIDEO_PAS, les autres recopiées).
Sans ces variables (sur le PC) : 100 %, 24 échantillons, toutes les images.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = Path.cwd()  # remplacé par --dir


def find_blender(given):
    if given:
        return given
    if os.environ.get("BLENDER"):
        return os.environ["BLENDER"]
    found = shutil.which("blender")
    if found:
        return found
    cands = sorted(glob.glob("C:/Program Files/Blender Foundation/Blender */blender.exe"))
    cands += ["/Applications/Blender.app/Contents/MacOS/Blender"]
    for c in reversed(cands):
        if Path(c).exists():
            return c
    raise SystemExit("Blender introuvable : installer Blender ou passer --blender <chemin>")


def find_py(given):
    if given:
        return given
    if os.environ.get("VIDEO_PY"):
        return os.environ["VIDEO_PY"]
    raise SystemExit("Python de la voix introuvable : définir VIDEO_PY (voir SKILL.md, section Outils)")


def run(cmd, label):
    t0 = time.time()
    print(f"== {label}", flush=True)
    subprocess.run(cmd, check=True, cwd=W)
    print(f"== {label} : {time.time() - t0:.0f} s", flush=True)


def main():
    global W
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("out", nargs="?", default="video.mp4")
    ap.add_argument("--dir", help="dossier de travail (story, voix, images, vidéo)")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--music")
    ap.add_argument("--py")
    ap.add_argument("--blender")
    ap.add_argument("--engine", choices=["eevee", "cycles"], default=os.environ.get("VIDEO_MOTEUR") or "eevee")
    a = ap.parse_args()
    if a.dir:
        W = Path(a.dir).resolve()
    W.mkdir(parents=True, exist_ok=True)
    story, out = str((W / a.story).resolve()), str((W / a.out).resolve())  # chemin absolu : inchangé
    run([find_py(a.py), str(HERE / "tts.py"), story], "voix")
    final = not (a.preview or a.stills)
    echelle = os.environ.get("VIDEO_ECHELLE", "100") if final else "50"
    echantillons = os.environ.get("VIDEO_ECHANTILLONS", "24") if final else "8"
    pas = os.environ.get("VIDEO_PAS", "1") if final else "1"
    cmd = [find_blender(a.blender), "-b", "--factory-startup", "-P", str(HERE / "scene3d.py"), "--",
           "--story", story, "--timing", "voice/timing.json", "--out", "shots",
           "--scale", echelle, "--samples", echantillons, "--step", pas,
           "--engine", a.engine, "--threads", os.environ.get("VIDEO_FILS", "0")]
    if a.stills:
        cmd.append("--stills")
    if a.only:
        cmd += ["--only", a.only]
    run(cmd, "rendu 3D")
    if a.stills:
        print(f"images de contrôle dans {W / 'stills'}")
        return
    asm = [sys.executable, str(HERE / "assemble.py"), story, out]
    if a.music:
        asm += ["--music", a.music]
    run(asm, "montage")


main()
