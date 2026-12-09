"""Prépare les poses du présentateur à partir de la planche de l'avatar (3 x 2 poses sur fond blanc).

Outil du PC (Pillow et numpy, absents du VPS), relancé seulement si l'avatar change :
  python pc/preparer_poses.py <planche.jpg> video/skills/video-2d-histoire/assets/presentateur
La planche : 2688 x 1512, tête droite, poses dans l'ordre neutre, bras ouverts, index levé / mains qui
expliquent, paumes vers le haut, main qui salue ; légende centrée en haut de chaque case (effacée).
Sortie : pose-<nom>.png (fond retiré), bouche-fermee.png, bouche-ouverte.png et pres.json (décalage
de chaque pose pour que son visage tombe sur celui de la pose 1, bouche et yeux de la pose 1, peau).
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

NOMS = ["neutre", "ouvert", "index", "explique", "question", "salut"]
LEGENDE = 100  # hauteur effacée en haut de chaque case
VISAGE = (340, 170, 560, 370)  # zone du visage (pose 1) pour l'alignement
BOUCHE = (402, 293, 492, 325)  # lèvres de la pose 1, sous la moustache
ZONE_BOUCHE = (390, 280, 505, 335)  # zone de recalage fin de la bouche
YEUX = [[411, 249], [480, 249]]
OEIL = [38, 12]
PEAU = (446, 215)  # point du front
OUVERTE = "explique"  # pose dont on prend la bouche ouverte (sourire, dents visibles)
# Les mains débordent parfois dans la case voisine : chaque pose est découpée avec une marge de chaque
# côté, puis seule la silhouette reliée au visage est gardée. Les positions ci-dessus sont mesurées dans
# la case (sans marge) ; décalées ici.
MARGE = 80
VISAGE, BOUCHE, ZONE_BOUCHE = (
    (z[0] + MARGE, z[1], z[2] + MARGE, z[3]) for z in (VISAGE, BOUCHE, ZONE_BOUCHE)
)
YEUX = [[x + MARGE, y] for x, y in YEUX]
PEAU = (PEAU[0] + MARGE, PEAU[1])
CENTRE = (446 + MARGE, 300)  # point du visage, dans la silhouette à garder


def gris(case: Image.Image, zone: tuple[int, int, int, int]) -> np.ndarray:
    """Zone en niveaux de gris, centrée et fenêtrée (corrélation de phase)."""
    a = np.asarray(case.crop(zone).convert("L"), dtype=float)
    return (a - a.mean()) * np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))


def decalage(ref: Image.Image, case: Image.Image, zone, base=(0, 0)) -> tuple[int, int]:
    """Position de la zone dans `case` moins sa position dans `ref` (en partant de `base`)."""
    ailleurs = (zone[0] + base[0], zone[1] + base[1], zone[2] + base[0], zone[3] + base[1])
    produit = np.fft.fft2(gris(ref, zone)) * np.conj(np.fft.fft2(gris(case, ailleurs)))
    r = np.fft.ifft2(produit / (np.abs(produit) + 1e-9)).real
    dy, dx = np.unravel_index(np.argmax(r), r.shape)
    dy = dy - r.shape[0] if dy > r.shape[0] // 2 else dy
    dx = dx - r.shape[1] if dx > r.shape[1] // 2 else dx
    return base[0] - int(dx), base[1] - int(dy)


def detourer(case: Image.Image) -> Image.Image:
    """Légende effacée, fond blanc retiré par remplissage depuis les bords."""
    c = case.copy()
    ImageDraw.Draw(c).rectangle([0, 0, c.width, LEGENDE], fill=(255, 255, 255))
    marque = (255, 0, 255)
    bords = [(x, 0) for x in range(0, c.width, 40)]
    bords += [(x, y) for y in range(0, c.height, 40) for x in (0, c.width - 1)]
    for p in bords:
        if c.getpixel(p) != marque:
            ImageDraw.floodfill(c, p, marque, thresh=16)
    plein = Image.fromarray((np.asarray(c) != marque).any(axis=2).astype(np.uint8) * 255).copy()
    ImageDraw.floodfill(plein, CENTRE, 128)  # la silhouette reliée au visage
    garde = Image.fromarray((np.asarray(plein) == 128).astype(np.uint8) * 255)
    sortie = case.copy()
    sortie.putalpha(garde.filter(ImageFilter.GaussianBlur(1.2)))
    return sortie


def sprite(case: Image.Image, d: tuple[int, int]) -> Image.Image:
    """Bouche découpée avec un bord elliptique adouci."""
    x0, y0 = BOUCHE[0] + d[0], BOUCHE[1] + d[1]
    s = case.crop((x0, y0, x0 + BOUCHE[2] - BOUCHE[0], y0 + BOUCHE[3] - BOUCHE[1]))
    w, h = s.size
    masque = Image.new("L", (w, h), 0)
    ImageDraw.Draw(masque).ellipse([5, 4, w - 5, h - 4], fill=255)
    s.putalpha(masque.filter(ImageFilter.GaussianBlur(3)))
    return s


def main() -> None:
    planche, sortie = Path(sys.argv[1]), Path(sys.argv[2])
    sortie.mkdir(parents=True, exist_ok=True)
    brute = Image.open(planche).convert("RGB")
    cw, ch = brute.width // 3, brute.height // 2
    im = Image.new("RGB", (brute.width + 2 * MARGE, brute.height), (255, 255, 255))
    im.paste(brute, (MARGE, 0))
    lw = cw + 2 * MARGE
    cases = [
        im.crop(((k % 3) * cw, (k // 3) * ch, (k % 3) * cw + lw, (k // 3 + 1) * ch))
        for k in range(6)
    ]
    visages = [decalage(cases[0], c, VISAGE) for c in cases]
    bouches = [decalage(cases[0], c, ZONE_BOUCHE, d) for c, d in zip(cases, visages, strict=True)]
    print("visages :", dict(zip(NOMS, visages, strict=True)))
    print("bouches :", dict(zip(NOMS, bouches, strict=True)))
    for nom, c in zip(NOMS, cases, strict=True):
        detourer(c).save(sortie / f"pose-{nom}.png", optimize=True)
    sprite(cases[0], bouches[0]).save(sortie / "bouche-fermee.png")
    k = NOMS.index(OUVERTE)
    sprite(cases[k], bouches[k]).save(sortie / "bouche-ouverte.png")
    peau = cases[0].getpixel(PEAU)
    pres = {
        "taille": [lw, ch],
        "centre_visage": [446 + MARGE, 260],
        "poses": {
            n: {"dx": v[0], "dy": v[1], "bx": b[0], "by": b[1]}
            for n, v, b in zip(NOMS, visages, bouches, strict=True)
        },
        "bouche": {
            "x": BOUCHE[0],
            "y": BOUCHE[1],
            "l": BOUCHE[2] - BOUCHE[0],
            "h": BOUCHE[3] - BOUCHE[1],
        },
        "yeux": YEUX,
        "oeil": OEIL,
        "peau": "#{:02x}{:02x}{:02x}".format(*peau),
    }
    (sortie / "pres.json").write_text(json.dumps(pres, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
