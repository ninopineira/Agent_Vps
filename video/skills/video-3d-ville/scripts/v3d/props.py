"""Catalogue d'accessoires. Convention : face avant vers −Y ; les objets posés ont leur base en z = 0 ;
les petits objets « à la main » sont centrés sur l'origine. Taille réelle en mètres (scale = 1)."""
import math
import random

from .geo import (PI, bar, block, box, capsule, cyl, empty, glass, glow, mat, metal, post, prism, shell, sphere,
                  text, tex, torus)

PROPS = {}  # nom -> (fonction, description, étendue (m) pour le cadrage, hauteur du centre)


def P(name, desc, ext=0.6, cz=0.3):
    def deco(fn):
        PROPS[name] = (fn, desc, ext, cz)
        return fn
    return deco


def build_prop(p, parent=None):
    t = p["type"]
    if t not in PROPS:
        raise SystemExit(f"accessoire inconnu : {t} (voir CATALOG.md)")
    g = empty(t, parent)
    PROPS[t][0](g, p, p.get("color"), str(p.get("text", "")))
    s = p.get("scale", 1.0)
    g.scale = (s, s, s)
    return g


def dim(p):
    _, _, ext, cz = PROPS.get(p["type"], (None, "", 0.6, 0.3))
    return ext, cz


# ================================================================ à la main (centrés)
@P("bottle", "biberon / bouteille d'eau", 0.3, 0)
def _(g, p, c, t):
    cyl(0.045, 0.16, (0, 0, 0), "#dcefff", g)
    cyl(0.05, 0.03, (0, 0, 0.09), c or "#4aa3df", g)
    cyl(0.025, 0.06, (0, 0, 0.13), "#e9c9a0", g, r2=0.012)


@P("wine", "bouteille de vin (text = étiquette)", 0.35, 0)
def _(g, p, c, t):
    cyl(0.04, 0.22, (0, 0, 0), c or "#3d1420", g, m=mat(c or "#3d1420", 0.15))
    cyl(0.015, 0.1, (0, 0, 0.16), c or "#3d1420", g)
    cyl(0.041, 0.07, (0, 0, -0.01), "#f2ead3", g)
    if t:
        text(t, 0.018, (0, -0.043, -0.01), "#5a1e2a", g)


@P("phone", "smartphone (text = heure / message à l'écran, color = écran)", 0.2, 0)
def _(g, p, c, t):
    box((0.085, 0.012, 0.17), (0, 0, 0), "#1c1c22", g, bevel=0.008)
    box((0.075, 0.004, 0.155), (0, -0.007, 0), m=glow(c or "#5b3fd1", 0.6), parent=g)
    if t:
        text(t, 0.018, (0, -0.011, 0.05), "#ffffff", g, emit=1.0)


@P("paper", "feuille avec en-tête rouge (text = AMENDE, PLAINTE…)", 0.3, 0)
def _(g, p, c, t):
    box((0.21, 0.004, 0.29), (0, 0, 0), "#ffffff", g)
    box((0.21, 0.006, 0.05), (0, -0.001, 0.12), c or "#d63031", g)
    if t:
        text(t, 0.03, (0, -0.006, 0.12), "#ffffff", g)
    for k in range(5):
        box((0.16, 0.006, 0.01), (0, -0.001, 0.05 - k * 0.04), "#b0b0b0", g)


@P("letter", "enveloppe", 0.25, 0)
def _(g, p, c, t):
    box((0.22, 0.006, 0.12), (0, 0, 0), c or "#f5efe0", g)
    prism(0.22, 0.006, 0.05, (0, -0.004, 0.0), "#e6dcc3", g, rot=(PI, 0, 0))
    if t:
        text(t, 0.02, (0, -0.006, -0.025), "#333333", g)


@P("card", "carte bancaire / carte vitale (text)", 0.12, 0)
def _(g, p, c, t):
    box((0.086, 0.003, 0.054), (0, 0, 0), c or "#1f6fd1", g, bevel=0.004)
    box((0.015, 0.004, 0.012), (-0.025, -0.001, 0.005), "#e0b030", g)
    if t:
        text(t, 0.008, (0.01, -0.003, -0.015), "#ffffff", g)


@P("money", "liasse de billets", 0.2, 0)
def _(g, p, c, t):
    box((0.16, 0.03, 0.075), (0, 0, 0), c or "#6dbf6a", g)
    box((0.04, 0.032, 0.076), (0, 0, 0), "#f3e9b8", g)
    text(t or "€", 0.04, (0.05, -0.017, 0), "#2f6b2c", g)


@P("coin", "grosse pièce d'or", 0.1, 0)
def _(g, p, c, t):
    cyl(0.05, 0.01, (0, 0, 0), m=mat(c or "#e2b13c", 0.25, 1.0), parent=g, rot=(PI / 2, 0, 0))
    text(t or "€", 0.04, (0, -0.007, 0), "#a07a1c", g)


@P("handcuffs", "menottes", 0.2, 0)
def _(g, p, c, t):
    m = metal()
    for x in (-0.07, 0.07):
        torus(0.05, 0.01, (x, 0, 0), m=m, parent=g, rot=(PI / 2, 0, 0))
    box((0.05, 0.01, 0.01), (0, 0, 0.05), m=m, parent=g)


@P("baguette", "baguette de pain (scale 5–15 pour une baguette géante)", 1.1, 0)
def _(g, p, c, t):
    g2 = empty("bag", g, (0, 0, 0), (0, PI / 2, 0))
    capsule(0.11, 0.9, c or "#d9a54a", g2, (0, 0, 0.45))
    for k in range(4):
        box((0.05, 0.2, 0.012), (-0.08, 0, 0.32 - k * 0.22), "#f1d48d", g2, rot=(0, 0, 0.5))


@P("croissant", "croissant", 0.2, 0)
def _(g, p, c, t):
    torus(0.06, 0.035, (0, 0, 0), c or "#d99a3f", g, rot=(PI / 2, 0, 0), arc=0.55)


@P("cheese", "part de fromage", 0.2, 0.05)
def _(g, p, c, t):
    prism(0.12, 0.2, 0.1, (0, 0, 0), c or "#f5c842", g, rot=(0, 0, PI / 2))
    for x, z in ((0.02, 0.03), (-0.03, 0.05)):
        sphere(0.012, (x, -0.06, z), "#d9a72a", g)


@P("banana", "banane", 0.2, 0)
def _(g, p, c, t):
    torus(0.12, 0.02, (0, 0, 0), c or "#f2d23c", g, rot=(PI / 2, 0, 0.3), arc=0.3)


@P("apple", "pomme", 0.1, 0)
def _(g, p, c, t):
    sphere(0.045, (0, 0, 0), c or "#d63031", g, scale=(1, 1, 0.9))
    post(0.004, 0.03, (0, 0, 0.035), "#5a3a1e", g)


@P("carrot", "carotte", 0.2, 0)
def _(g, p, c, t):
    cyl(0.025, 0.16, (0, 0, 0), c or "#f0812a", g, r2=0.003, rot=(PI, 0, 0))
    cyl(0.01, 0.05, (0, 0, 0.1), "#4caf50", g)


@P("ice_cream", "cornet de glace", 0.2, 0)
def _(g, p, c, t):
    cyl(0.035, 0.12, (0, 0, -0.06), "#d9a55a", g, r2=0.003, rot=(PI, 0, 0))
    sphere(0.042, (0, 0, 0.02), c or "#f7a1c4", g)


@P("donut", "donut", 0.15, 0)
def _(g, p, c, t):
    torus(0.045, 0.025, (0, 0, 0), "#d9a05b", g, rot=(PI / 2, 0, 0))
    torus(0.045, 0.026, (0, -0.006, 0), c or "#f06ea9", g, rot=(PI / 2, 0, 0))


@P("burger", "hamburger", 0.15, 0.05)
def _(g, p, c, t):
    shell(1, (0, 0, 0.05), "#d9953f", g, scale=(0.07, 0.07, 0.04), keep=lambda co: co.z > -0.05, thick=0.01)
    cyl(0.072, 0.018, (0, 0, 0.04), "#6b3b1f", g)
    cyl(0.075, 0.006, (0, 0, 0.052), "#5fbf3a", g)
    cyl(0.073, 0.006, (0, 0, 0.03), "#f5c842", g)
    cyl(0.068, 0.022, (0, 0, 0.012), "#d9953f", g)


@P("pizza", "pizza (à plat ; rot3 [90,0,0] pour la montrer)", 0.4, 0)
def _(g, p, c, t):
    cyl(0.16, 0.015, (0, 0, 0), "#e0a85a", g)
    cyl(0.145, 0.017, (0, 0, 0.002), c or "#d9442b", g)
    rnd = random.Random(3)
    for _ in range(7):
        a, r = rnd.uniform(0, 2 * PI), rnd.uniform(0.03, 0.11)
        cyl(0.018, 0.02, (r * math.cos(a), r * math.sin(a), 0.006), "#a0281c", g)


@P("cake", "gâteau d'anniversaire (text)", 0.4, 0.15)
def _(g, p, c, t):
    post(0.17, 0.12, (0, 0, 0), "#f7e1c4", g)
    post(0.175, 0.03, (0, 0, 0.12), c or "#f48fb1", g)
    for k in range(5):
        a = 2 * PI * k / 5
        post(0.006, 0.05, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.15), "#ffffff", g)
        sphere(0.008, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.205), m=glow("#ffb300", 4), parent=g)
    if t:
        text(t, 0.03, (0, -0.172, 0.06), "#c2185b", g)


@P("mug", "tasse / mug (text)", 0.15, 0)
def _(g, p, c, t):
    cyl(0.04, 0.09, (0, 0, 0), c or "#ffffff", g)
    torus(0.025, 0.007, (0.045, 0, 0), c or "#ffffff", g, rot=(PI / 2, 0, 0))
    cyl(0.036, 0.005, (0, 0, 0.04), "#4b2c1a", g)
    if t:
        text(t, 0.015, (0, -0.042, 0), "#333333", g)


@P("cup", "pot de yaourt / gobelet (text) ; base au sol, scale 10–15 pour un pot géant", 0.12, 0.045)
def _(g, p, c, t):
    cyl(0.05, 0.08, (0, 0, 0.04), "#ffffff", g, r2=0.058)
    cyl(0.056, 0.03, (0, 0, 0.045), c or "#6abf3a", g)
    if t:
        text(t, 0.014, (0, -0.058, 0.045), "#ffffff", g)


@P("toilet_paper", "rouleau de papier toilette", 0.15, 0)
def _(g, p, c, t):
    cyl(0.055, 0.1, (0, 0, 0), c or "#ffffff", g, rot=(0, PI / 2, 0))
    cyl(0.02, 0.102, (0, 0, 0), "#b38b5d", g, rot=(0, PI / 2, 0))


@P("plunger", "ventouse de plombier", 0.5, 0)
def _(g, p, c, t):
    cyl(0.012, 0.4, (0, 0, 0.05), "#a0662f", g)
    shell(1, (0, 0, -0.15), c or "#c0392b", g, scale=(0.07, 0.07, 0.06), keep=lambda co: co.z > 0, thick=0.008)


@P("key", "grosse clé", 0.15, 0)
def _(g, p, c, t):
    m = mat(c or "#e2b13c", 0.3, 1.0)
    torus(0.025, 0.008, (0, 0, 0.05), m=m, parent=g, rot=(PI / 2, 0, 0))
    box((0.012, 0.01, 0.09), (0, 0, -0.01), m=m, parent=g)
    box((0.025, 0.01, 0.012), (0.012, 0, -0.045), m=m, parent=g)


@P("remote", "télécommande", 0.2, 0)
def _(g, p, c, t):
    box((0.05, 0.02, 0.17), (0, 0, 0), c or "#222428", g, bevel=0.01)
    cyl(0.01, 0.01, (0, -0.012, 0.05), "#e53935", g, rot=(PI / 2, 0, 0))
    for k in range(6):
        cyl(0.007, 0.01, ((k % 2 - 0.5) * 0.02, -0.012, -0.01 - k // 2 * 0.025), "#9aa0a6", g, rot=(PI / 2, 0, 0))


@P("controller", "manette de jeu", 0.2, 0)
def _(g, p, c, t):
    box((0.16, 0.05, 0.07), (0, 0, 0), c or "#2b2d31", g, bevel=0.03)
    for x, col in ((0.05, "#e53935"), (0.065, "#43a047"), (0.035, "#1e88e5")):
        sphere(0.008, (x, -0.027, 0.01 if x != 0.05 else 0.02), col, g)
    cyl(0.012, 0.01, (-0.045, -0.027, 0.01), "#111111", g, rot=(PI / 2, 0, 0))


@P("book", "livre (text = titre)", 0.25, 0)
def _(g, p, c, t):
    box((0.16, 0.035, 0.22), (0, 0, 0), c or "#2e5e9e", g, bevel=0.006)
    box((0.15, 0.03, 0.21), (0.006, 0, 0), "#f5f0e1", g)
    if t:
        text(t, 0.022, (0, -0.019, 0.04), "#ffffff", g)


@P("laptop", "ordinateur portable ouvert (text = écran) ; base en z = 0", 0.4, 0.1)
def _(g, p, c, t):
    box((0.34, 0.24, 0.015), (0, 0, 0.0075), c or "#b8bec6", g, bevel=0.005)
    box((0.34, 0.015, 0.22), (0, 0.12, 0.11), c or "#b8bec6", g, bevel=0.005, rot=(-0.25, 0, 0))
    box((0.31, 0.005, 0.19), (0, 0.11, 0.11), m=glow("#dde8ff", 0.6), parent=g, rot=(-0.25, 0, 0))
    if t:
        text(t, 0.03, (0, 0.104, 0.115), "#1f3c88", g, rot=(PI / 2 - 0.25, 0, 0))


@P("mic", "micro", 0.25, 0)
def _(g, p, c, t):
    cyl(0.018, 0.16, (0, 0, -0.05), c or "#222428", g, r2=0.024)
    sphere(0.04, (0, 0, 0.06), "#9aa0a6", g, m=metal("#9aa0a6"))


@P("guitar", "guitare", 0.9, 0)
def _(g, p, c, t):
    for z, r in ((-0.15, 0.17), (0.05, 0.13)):
        cyl(r, 0.08, (0, 0, z), c or "#c0392b", g, rot=(PI / 2, 0, 0))
    cyl(0.04, 0.085, (0, -0.002, -0.05), "#1b1b1b", g, rot=(PI / 2, 0, 0))
    box((0.05, 0.03, 0.45), (0, 0, 0.35), "#6b4423", g)
    box((0.07, 0.035, 0.1), (0, 0, 0.6), "#2b1b10", g)


@P("ball", "ballon (color)", 0.25, 0)
def _(g, p, c, t):
    sphere(0.11, (0, 0, 0), c or "#f5f5f5", g)
    if not c:
        for k in range(6):
            a = 2 * PI * k / 6
            sphere(0.035, (0.095 * math.cos(a), 0.0, 0.095 * math.sin(a)), "#222222", g, scale=(1, 0.6, 1))


@P("trophy", "trophée doré (text) ; base au sol", 0.4, 0.2)
def _(g, p, c, t):
    m = mat(c or "#e2b13c", 0.25, 1.0)
    block((0.14, 0.14, 0.05), (0, 0, 0), "#3e2c1c", g)
    post(0.02, 0.1, (0, 0, 0.05), m=m, parent=g)
    shell(1, (0, 0, 0.3), c or "#e2b13c", g, scale=(0.1, 0.1, 0.15), keep=lambda co: co.z < 0.2, thick=0.05)
    if t:
        text(t, 0.02, (0, -0.072, 0.025), "#e2b13c", g)


@P("crown", "couronne", 0.25, 0)
def _(g, p, c, t):
    m = mat(c or "#e2b13c", 0.25, 1.0)
    cyl(0.1, 0.05, (0, 0, 0), m=m, parent=g)
    for k in range(6):
        a = 2 * PI * k / 6
        cyl(0.025, 0.06, (0.09 * math.cos(a), 0.09 * math.sin(a), 0.05), m=m, parent=g, r2=0.002, seg=8)
        sphere(0.012, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.0), "#d63031", g)


@P("gift", "paquet cadeau ; base au sol", 0.4, 0.15)
def _(g, p, c, t):
    block((0.3, 0.3, 0.25), (0, 0, 0), c or "#e53935", g, bevel=0.01)
    block((0.06, 0.305, 0.255), (0, 0, 0), "#ffd54f", g)
    block((0.305, 0.06, 0.255), (0, 0, 0), "#ffd54f", g)
    for a in (0.6, -0.6):
        torus(0.04, 0.012, (0, 0, 0.28), "#ffd54f", g, rot=(PI / 2, 0, a))


@P("suitcase", "valise ; base au sol", 0.7, 0.3)
def _(g, p, c, t):
    block((0.45, 0.25, 0.6), (0, 0, 0.04), c or "#2e5e9e", g, bevel=0.04)
    bar((-0.08, 0, 0.64), (-0.08, 0, 0.72), 0.01, "#222222", g)
    bar((0.08, 0, 0.64), (0.08, 0, 0.72), 0.01, "#222222", g)
    bar((-0.08, 0, 0.72), (0.08, 0, 0.72), 0.012, "#222222", g)
    for x in (-0.17, 0.17):
        sphere(0.03, (x, 0, 0.03), "#222222", g)


@P("broom", "balai", 1.3, 0)
def _(g, p, c, t):
    cyl(0.015, 1.1, (0, 0, 0.1), "#a0662f", g)
    block((0.25, 0.05, 0.12), (0, 0, -0.55), c or "#e6c35c", g, bevel=0.01)


@P("hammer", "marteau", 0.35, 0)
def _(g, p, c, t):
    cyl(0.015, 0.3, (0, 0, -0.05), "#a0662f", g)
    box((0.14, 0.04, 0.04), (0, 0, 0.11), m=metal("#6d737a"), parent=g)


@P("umbrella", "parapluie ouvert (tenu)", 0.9, 0.3)
def _(g, p, c, t):
    cyl(0.01, 0.9, (0, 0, 0.15), "#333333", g)
    shell(1, (0, 0, 0.55), c or "#e53935", g, scale=(0.5, 0.5, 0.25), keep=lambda co: co.z > 0)


@P("sign", "panneau sur pied (text, color) ; base au sol", 1.8, 1.2)
def _(g, p, c, t):
    post(0.03, 1.6, (0, 0.03, 0), "#8d949b", g)
    box((0.9, 0.04, 0.5), (0, 0, 1.55), c or "#1e88e5", g, bevel=0.02)
    text(t, 0.12, (0, -0.03, 1.55), "#ffffff", g)


@P("icon", "grosse pastille flottante avec une lettre (text, color) : notification, Bluetooth…", 0.5, 0)
def _(g, p, c, t):
    cyl(0.25, 0.04, (0, 0, 0), c or "#1e88e5", g, rot=(PI / 2, 0, 0))
    text(t or "!", 0.28, (0, -0.03, 0), "#ffffff", g)


@P("bubble", "bulle de BD (text) flottante", 0.8, 0)
def _(g, p, c, t):
    sphere(1, (0, 0, 0), c or "#ffffff", g, scale=(0.45, 0.06, 0.25))
    cyl(0.07, 0.15, (-0.2, 0, -0.27), c or "#ffffff", g, r2=0.0, rot=(0, 0.5, 0), seg=12)
    if t:
        text(t, 0.09, (0, -0.07, 0), "#111111", g)


@P("text", "texte 3D flottant (text, size, color)", 0.6, 0)
def _(g, p, c, t):
    text(t, p.get("size", 0.3), (0, 0, 0), c or "#ffffff", g, extrude=0.03)


@P("box", "boîte générique (size [l,p,h], color, text) ; base au sol", 0.6, 0.25)
def _(g, p, c, t):
    size = p.get("size", [0.5, 0.5, 0.5])
    block(size, (0, 0, 0), c or "#d0d0d0", g, bevel=min(size) * 0.1)
    if t:
        text(t, size[2] * 0.25, (0, -size[1] / 2 - 0.01, size[2] / 2), p.get("text_color", "#222222"), g)


@P("crate", "caisse en bois ; base au sol", 0.6, 0.25)
def _(g, p, c, t):
    block((0.5, 0.5, 0.5), (0, 0, 0), c or "#c08a4e", g, bevel=0.01)
    for z in (0.08, 0.42):
        block((0.52, 0.52, 0.06), (0, 0, z - 0.03), "#9a6a37", g)
    if t:
        text(t, 0.08, (0, -0.265, 0.25), "#3e2a14", g)


@P("bin", "poubelle ; base au sol", 0.9, 0.45)
def _(g, p, c, t):
    block((0.5, 0.55, 0.85), (0, 0, 0.05), c or "#2e7d32", g, bevel=0.03)
    block((0.54, 0.6, 0.06), (0, 0, 0.9), c or "#256b29", g, bevel=0.02)
    for x in (-0.2, 0.2):
        cyl(0.06, 0.04, (x, 0.25, 0.06), "#111111", g, rot=(0, PI / 2, 0))


# ================================================================ maison & mobilier (base au sol)
@P("chair", "chaise", 0.9, 0.45)
def _(g, p, c, t):
    col = c or "#b07a48"
    block((0.45, 0.45, 0.05), (0, 0, 0.45), col, g, bevel=0.01)
    block((0.45, 0.05, 0.5), (0, 0.2, 0.5), col, g, bevel=0.01)
    for x in (-0.2, 0.2):
        for y in (-0.2, 0.2):
            block((0.04, 0.04, 0.45), (x, y, 0), col, g)


@P("stool", "tabouret", 0.5, 0.25)
def _(g, p, c, t):
    post(0.2, 0.06, (0, 0, 0.44), c or "#b9bec4", g)
    post(0.05, 0.44, (0, 0, 0), "#7d838a", g)
    post(0.18, 0.02, (0, 0, 0), "#7d838a", g)


@P("table", "table", 1.2, 0.6)
def _(g, p, c, t):
    block((1.2, 0.7, 0.05), (0, 0, 0.72), c or "#c58b4e", g, bevel=0.01)
    for x in (-0.55, 0.55):
        for y in (-0.3, 0.3):
            block((0.05, 0.05, 0.72), (x, y, 0), c or "#a8733f", g)


@P("desk", "bureau d'écolier / de travail", 1.2, 0.5)
def _(g, p, c, t):
    block((1.0, 0.55, 0.04), (0, 0, 0.72), c or "#e6d3b3", g, bevel=0.01)
    for x in (-0.46, 0.46):
        block((0.04, 0.5, 0.72), (x, 0, 0), "#7d838a", g)


@P("sofa", "canapé (color)", 2.4, 0.5)
def _(g, p, c, t):
    col = c or "#4f8a5b"
    block((2.4, 0.9, 0.42), (0, 0, 0.03), col, g, bevel=0.06)
    block((2.4, 0.25, 0.75), (0, 0.33, 0.32), col, g, bevel=0.08)
    for sx in (-1.15, 1.15):
        block((0.25, 0.9, 0.6), (sx, 0, 0.05), col, g, bevel=0.08)


@P("armchair", "fauteuil", 1.0, 0.5)
def _(g, p, c, t):
    col = c or "#8e4b3b"
    block((0.9, 0.85, 0.42), (0, 0, 0.03), col, g, bevel=0.06)
    block((0.9, 0.22, 0.6), (0, 0.32, 0.4), col, g, bevel=0.08)
    for sx in (-0.4, 0.4):
        block((0.18, 0.85, 0.6), (sx, 0, 0.05), col, g, bevel=0.06)


@P("bed", "lit (color = couette)", 2.0, 0.4)
def _(g, p, c, t):
    block((1.5, 2.0, 0.35), (0, 0.2, 0), "#9c6b3d", g, bevel=0.03)
    block((1.45, 1.95, 0.18), (0, 0.2, 0.35), "#f4f4f4", g, bevel=0.06)
    block((1.47, 1.3, 0.1), (0, -0.1, 0.48), c or "#3f7cc4", g, bevel=0.04)
    block((0.6, 0.35, 0.14), (0, 0.95, 0.53), "#ffffff", g, bevel=0.06)
    block((1.5, 0.08, 1.0), (0, 1.2, 0), "#9c6b3d", g, bevel=0.02)


@P("hospital_bed", "lit d'hôpital", 2.0, 0.5)
def _(g, p, c, t):
    block((1.0, 2.0, 0.08), (0, 0.2, 0.55), "#d9dde2", g, bevel=0.02)
    block((0.95, 1.95, 0.12), (0, 0.2, 0.63), "#ffffff", g, bevel=0.05)
    block((0.97, 1.2, 0.06), (0, -0.1, 0.74), c or "#9ec9e8", g, bevel=0.03)
    for y in (-0.7, 1.1):
        for x in (-0.45, 0.45):
            post(0.02, 0.55, (x, y, 0), "#9aa0a6", g)
    bar((-0.5, -0.5, 0.85), (-0.5, 0.6, 0.85), 0.015, "#9aa0a6", g)


@P("lamp", "lampadaire d'intérieur (allumé)", 1.8, 0.9)
def _(g, p, c, t):
    post(0.18, 0.03, (0, 0, 0), "#333333", g)
    post(0.015, 1.5, (0, 0, 0), "#333333", g)
    post(0.2, 0.3, (0, 0, 1.45), m=glow(c or "#fff1c6", 1.5), parent=g, r2=0.12)


@P("tv", "télé à écran plat sur meuble (text, color = écran)", 1.4, 0.8)
def _(g, p, c, t):
    block((1.4, 0.45, 0.45), (0, 0, 0), "#5d4636", g, bevel=0.02)
    block((1.25, 0.06, 0.72), (0, 0, 0.5), "#111111", g, bevel=0.01)
    box((1.17, 0.01, 0.64), (0, -0.032, 0.86), m=glow(c or "#3d7bd9", 0.8), parent=g)
    if t:
        text(t, 0.1, (0, -0.04, 0.86), "#ffffff", g, emit=1.0)


@P("monitor", "écran d'ordinateur avec bandeau (text = titre, color = bandeau) ; centré", 0.7, 0)
def _(g, p, c, t):
    box((0.95, 0.05, 0.6), (0, 0, 0), "#16161a", g, bevel=0.015)
    box((0.88, 0.01, 0.53), (0, -0.026, 0), m=glow("#ffffff", 0.3), parent=g)
    box((0.88, 0.012, 0.11), (0, -0.03, 0.21), c or "#1f3c88", g)
    box((0.88, 0.012, 0.012), (0, -0.031, 0.15), "#e0322f", g)
    if t:
        text(t, 0.065, (0, -0.04, 0.21), "#ffffff", g)
    for k in range(4):
        box((0.6, 0.006, 0.05), (0.08, -0.033, 0.07 - k * 0.09), "#e9edf2", g)
    cyl(0.03, 0.2, (0, 0.04, -0.4), "#16161a", g)


@P("computer", "ordinateur de bureau posé (écran + clavier) ; text = écran", 0.8, 0.3)
def _(g, p, c, t):
    block((0.6, 0.04, 0.38), (0, 0.1, 0.12), "#1c1c22", g, bevel=0.01)
    box((0.56, 0.01, 0.34), (0, 0.075, 0.31), m=glow(c or "#dfe9ff", 0.5), parent=g)
    post(0.02, 0.12, (0, 0.12, 0), "#1c1c22", g)
    block((0.45, 0.15, 0.02), (0, -0.12, 0), "#d9dde2", g, bevel=0.005)
    if t:
        text(t, 0.05, (0, 0.068, 0.31), "#1f3c88", g)


@P("fridge", "frigo (text = magnet)", 1.8, 0.9)
def _(g, p, c, t):
    block((0.75, 0.7, 1.8), (0, 0, 0), c or "#f2f4f5", g, bevel=0.04)
    box((0.74, 0.01, 0.01), (0, -0.351, 1.15), "#c8cdd2", g)
    for z in (1.4, 0.8):
        box((0.03, 0.05, 0.25), (0.3, -0.37, z), "#b0b6bd", g, bevel=0.01)
    if t:
        text(t, 0.06, (-0.05, -0.36, 1.4), "#e53935", g)


@P("oven", "cuisinière avec four", 1.0, 0.45)
def _(g, p, c, t):
    block((0.75, 0.65, 0.9), (0, 0, 0), c or "#f2f4f5", g, bevel=0.02)
    box((0.55, 0.01, 0.4), (0, -0.33, 0.4), "#2b2d31", g)
    for x in (-0.18, 0.18):
        for y in (-0.15, 0.15):
            cyl(0.1, 0.01, (x, y, 0.905), "#2b2d31", g)
    for k in range(4):
        cyl(0.025, 0.03, (-0.25 + k * 0.17, -0.34, 0.78), "#333333", g, rot=(PI / 2, 0, 0))


@P("sink", "évier / lavabo sur meuble", 1.0, 0.45)
def _(g, p, c, t):
    block((0.9, 0.55, 0.85), (0, 0, 0), c or "#ffffff", g, bevel=0.02)
    block((0.5, 0.35, 0.05), (0, 0, 0.85), "#c8cdd2", g)
    bar((0, 0.2, 0.88), (0, 0.2, 1.08), 0.015, m=metal(), parent=g)
    bar((0, 0.2, 1.08), (0, 0.05, 1.05), 0.015, m=metal(), parent=g)


@P("washing_machine", "machine à laver", 0.9, 0.45)
def _(g, p, c, t):
    block((0.6, 0.6, 0.85), (0, 0, 0), c or "#f2f4f5", g, bevel=0.03)
    torus(0.19, 0.03, (0, -0.31, 0.4), "#b0b6bd", g, rot=(PI / 2, 0, 0))
    cyl(0.18, 0.02, (0, -0.305, 0.4), m=glass("#6fa8dc"), parent=g, rot=(PI / 2, 0, 0))
    cyl(0.03, 0.02, (0.2, -0.31, 0.75), "#666b70", g, rot=(PI / 2, 0, 0))


@P("toilet", "WC", 0.9, 0.4)
def _(g, p, c, t):
    col = c or "#ffffff"
    post(0.15, 0.38, (0, 0, 0), col, g, r2=0.12)
    cyl(0.2, 0.06, (0, -0.05, 0.41), col, g)
    torus(0.15, 0.03, (0, -0.05, 0.45), col, g)
    block((0.4, 0.18, 0.4), (0, 0.18, 0.4), col, g, bevel=0.03)


@P("bathtub", "baignoire", 1.7, 0.3)
def _(g, p, c, t):
    block((1.6, 0.75, 0.55), (0, 0, 0), c or "#ffffff", g, bevel=0.08)
    block((1.45, 0.6, 0.02), (0, 0, 0.5), "#9fd3f0", g)
    bar((0.7, 0.25, 0.55), (0.7, 0.25, 0.8), 0.015, m=metal(), parent=g)


@P("shower", "cabine de douche", 2.0, 1.0)
def _(g, p, c, t):
    block((0.9, 0.9, 0.08), (0, 0, 0), "#ffffff", g)
    block((0.9, 0.02, 2.0), (0, -0.44, 0.08), m=glass(), parent=g)
    bar((0, 0.4, 0.08), (0, 0.4, 1.9), 0.015, m=metal(), parent=g)
    cyl(0.1, 0.02, (0, 0.3, 1.9), m=metal(), parent=g)


@P("mirror", "miroir mural (z = hauteur du centre)", 0.8, 0)
def _(g, p, c, t):
    box((0.6, 0.03, 0.8), (0, 0, 0), c or "#d9c27a", g, bevel=0.02)
    box((0.52, 0.01, 0.72), (0, -0.016, 0), m=mat("#dfe9f2", 0.02, 1.0), parent=g)


@P("wardrobe", "armoire", 2.0, 1.0)
def _(g, p, c, t):
    block((1.2, 0.6, 2.0), (0, 0, 0), c or "#a57448", g, bevel=0.02)
    box((0.005, 0.01, 1.9), (0, -0.301, 1.0), "#7a5233", g)
    for x in (-0.06, 0.06):
        box((0.02, 0.04, 0.2), (x, -0.32, 1.05), "#d9c27a", g)


@P("bookshelf", "bibliothèque remplie de livres", 2.0, 1.0)
def _(g, p, c, t):
    block((1.2, 0.35, 2.0), (0, 0, 0), c or "#8a5a3b", g)
    rnd = random.Random(5)
    cols = ["#c0392b", "#2e86c1", "#27ae60", "#f39c12", "#8e44ad", "#16a085", "#d35400"]
    for k in range(4):
        z = 0.1 + k * 0.48
        block((1.1, 0.3, 0.03), (0, -0.02, z), "#6b4423", g)
        x = -0.52
        while x < 0.5:
            w = rnd.uniform(0.04, 0.08)
            h = rnd.uniform(0.28, 0.4)
            block((w, 0.25, h), (x + w / 2, -0.05, z + 0.03), rnd.choice(cols), g)
            x += w + 0.005


@P("shelf", "rayon de supermarché garni de produits", 2.0, 0.9)
def _(g, p, c, t):
    block((2.0, 0.5, 1.8), (0, 0.05, 0), c or "#d9dde2", g)
    rnd = random.Random(9)
    cols = ["#e53935", "#fdd835", "#43a047", "#1e88e5", "#fb8c00", "#8e24aa", "#ffffff"]
    for k in range(4):
        z = 0.15 + k * 0.42
        block((2.0, 0.5, 0.03), (0, -0.05, z), "#b0b6bd", g)
        x = -0.95
        while x < 0.9:
            col = rnd.choice(cols)
            if rnd.random() < 0.5:
                block((0.12, 0.12, 0.25), (x + 0.06, -0.15, z + 0.03), col, g, bevel=0.01)
            else:
                post(0.05, 0.22, (x + 0.06, -0.15, z + 0.03), col, g)
            x += 0.14


@P("counter", "comptoir / guichet (text = pancarte au-dessus, color)", 2.0, 0.6)
def _(g, p, c, t):
    block((2.0, 0.6, 1.0), (0, 0, 0), c or "#e8e2d6", g, bevel=0.02)
    block((2.1, 0.7, 0.05), (0, 0, 1.0), "#5d4636", g, bevel=0.01)
    if t:
        box((1.0, 0.04, 0.28), (0, 0.3, 2.2), "#1f3c88", g, bevel=0.02)
        text(t, 0.13, (0, 0.27, 2.2), "#ffffff", g)


@P("checkout", "caisse de supermarché avec tapis", 1.6, 0.5)
def _(g, p, c, t):
    block((1.6, 0.6, 0.85), (0, 0, 0), c or "#d9dde2", g, bevel=0.02)
    block((1.2, 0.45, 0.02), (-0.15, 0, 0.85), "#222222", g)
    block((0.35, 0.3, 0.25), (0.55, 0, 0.85), "#2b2d31", g, bevel=0.02)
    box((0.3, 0.01, 0.18), (0.55, -0.16, 1.0), m=glow("#7ee081", 0.6), parent=g)


@P("display_case", "vitrine réfrigérée de boulangerie avec pains", 1.6, 0.6)
def _(g, p, c, t):
    block((1.6, 0.6, 0.9), (0, 0, 0), c or "#c08a4e", g, bevel=0.02)
    block((1.6, 0.6, 0.45), (0, 0, 0.9), m=glass(), parent=g)
    for k in range(5):
        g2 = empty("pain", g, (-0.6 + k * 0.3, -0.05, 0.98), (0, PI / 2, 0.2))
        capsule(0.05, 0.18, "#d9a54a", g2, (0, 0, 0.09))


@P("cash_register", "caisse enregistreuse", 0.5, 0.2)
def _(g, p, c, t):
    block((0.4, 0.35, 0.12), (0, 0, 0), c or "#2b2d31", g, bevel=0.02)
    block((0.3, 0.25, 0.1), (0, 0.03, 0.12), c or "#2b2d31", g, bevel=0.02, rot=(0.4, 0, 0))
    block((0.25, 0.05, 0.15), (0, 0.12, 0.2), "#1c1c22", g)
    box((0.22, 0.01, 0.1), (0, 0.095, 0.29), m=glow("#7ee081", 0.6), parent=g)


@P("blackboard", "tableau noir mural (text écrit à la craie) ; base au sol", 3.0, 1.4)
def _(g, p, c, t):
    block((2.6, 0.06, 1.3), (0, 0, 0.8), "#8a5a3b", g)
    block((2.45, 0.07, 1.15), (0, 0, 0.875), c or "#24452f", g)
    if t:
        text(t, 0.16, (0, -0.04, 1.45), "#f2f2f2", g)


@P("frame", "tableau accroché (z = centre ; color = peinture)", 0.8, 0)
def _(g, p, c, t):
    box((0.7, 0.04, 0.55), (0, 0, 0), "#c9a227", g, bevel=0.01)
    box((0.6, 0.045, 0.45), (0, -0.002, 0), c or "#7fb3d5", g)
    sphere(0.08, (0.12, -0.03, 0.08), "#f9e79f", g, scale=(1, 0.2, 1))
    prism(0.5, 0.01, 0.2, (-0.05, -0.028, -0.22), "#27ae60", g, rot=(PI / 2, 0, 0))


@P("clock", "horloge murale (z = centre)", 0.45, 0)
def _(g, p, c, t):
    cyl(0.2, 0.05, (0, 0, 0), c or "#222428", g, rot=(PI / 2, 0, 0))
    cyl(0.18, 0.052, (0, -0.002, 0), "#ffffff", g, rot=(PI / 2, 0, 0))
    box((0.012, 0.01, 0.12), (0, -0.03, 0.05), "#111111", g)
    box((0.09, 0.01, 0.012), (0.04, -0.03, 0), "#111111", g)


@P("plant", "plante en pot", 1.0, 0.5)
def _(g, p, c, t):
    post(0.17, 0.3, (0, 0, 0), "#c46a3a", g, r2=0.21)
    for k in range(7):
        a = 2 * PI * k / 7
        sphere(0.17, (0.12 * math.cos(a), 0.12 * math.sin(a), 0.55 + 0.1 * (k % 2)), c or "#3f9b4f", g, seg=16)
    sphere(0.2, (0, 0, 0.75), c or "#3f9b4f", g, seg=16)


@P("curtain", "rideau / paravent", 2.0, 1.0)
def _(g, p, c, t):
    bar((-0.8, 0, 2.0), (0.8, 0, 2.0), 0.015, "#9aa0a6", g)
    for k in range(8):
        cyl(0.11, 1.9, (-0.7 + k * 0.2, 0, 1.0), c or "#9ec9e8", g, seg=12)


@P("bars", "barreaux de cellule (largeur 3 m)", 3.0, 1.2)
def _(g, p, c, t):
    m = metal(c or "#6d737a")
    for k in range(16):
        post(0.025, 2.4, (-1.5 + k * 0.2, 0, 0), m=m, parent=g, seg=12)
    for z in (0.05, 1.2, 2.35):
        box((3.1, 0.06, 0.06), (0, 0, z), m=m, parent=g)


@P("menu_board", "tableau de menu lumineux (z = centre)", 2.0, 0)
def _(g, p, c, t):
    box((2.4, 0.08, 0.8), (0, 0, 0), "#1c1c22", g)
    for k, col in enumerate(("#e53935", "#fbc02d", "#43a047")):
        box((0.7, 0.01, 0.6), (-0.8 + k * 0.8, -0.045, 0), m=glow(col, 0.5), parent=g)
    if t:
        text(t, 0.12, (0, -0.06, 0.25), "#ffffff", g, emit=1.0)


@P("tray", "plateau repas fast-food", 0.45, 0)
def _(g, p, c, t):
    box((0.4, 0.3, 0.02), (0, 0, 0), c or "#c0392b", g, bevel=0.01)
    post(0.04, 0.14, (0.1, 0, 0.01), "#e53935", g)
    block((0.12, 0.06, 0.1), (-0.1, 0, 0.01), "#f5c842", g)


@P("ticket_machine", "borne à tickets d'attente", 1.5, 0.7)
def _(g, p, c, t):
    block((0.45, 0.35, 1.4), (0, 0, 0), c or "#e53935", g, bevel=0.04)
    box((0.3, 0.01, 0.22), (0, -0.18, 1.1), m=glow("#dde8ff", 0.6), parent=g)
    box((0.1, 0.02, 0.02), (0, -0.18, 0.85), "#111111", g)
    text(t or "TICKET", 0.05, (0, -0.18, 0.7), "#ffffff", g)


@P("queue_display", "écran « numéro appelé » (text = numéro ; z = centre)", 0.7, 0)
def _(g, p, c, t):
    box((0.7, 0.06, 0.35), (0, 0, 0), "#111111", g, bevel=0.01)
    text(t or "A 042", 0.15, (0, -0.035, 0), c or "#ff5252", g, emit=2.0)


@P("atm", "distributeur de billets", 1.8, 0.9)
def _(g, p, c, t):
    block((0.7, 0.5, 1.7), (0, 0, 0), c or "#5d6d7e", g, bevel=0.02)
    box((0.35, 0.01, 0.25), (0, -0.251, 1.25), m=glow("#4fc3f7", 0.6), parent=g)
    block((0.4, 0.15, 0.04), (0, -0.3, 1.0), "#2b2d31", g, rot=(0.3, 0, 0))
    box((0.2, 0.02, 0.02), (0, -0.26, 0.85), "#111111", g)
    text(t or "€", 0.15, (0, -0.255, 1.55), "#ffffff", g)


@P("vault", "porte de coffre-fort (z = centre)", 2.0, 0)
def _(g, p, c, t):
    cyl(0.9, 0.3, (0, 0, 0), m=metal(c or "#8d949b"), parent=g, rot=(PI / 2, 0, 0))
    torus(0.25, 0.04, (0, -0.2, 0), m=metal("#5d6d7e"), parent=g, rot=(PI / 2, 0, 0))
    for a in (0, PI / 3, 2 * PI / 3):
        box((0.6, 0.04, 0.05), (0, -0.2, 0), m=metal("#5d6d7e"), parent=g, rot=(0, a, 0))


@P("vending_machine", "distributeur de boissons", 1.9, 0.95)
def _(g, p, c, t):
    block((0.9, 0.7, 1.9), (0, 0, 0), c or "#c62828", g, bevel=0.03)
    box((0.55, 0.01, 1.2), (-0.1, -0.351, 1.15), m=glass("#e3f2fd"), parent=g)
    for i in range(4):
        for j in range(3):
            post(0.04, 0.15, (-0.28 + j * 0.18, -0.2, 0.65 + i * 0.3), ["#fdd835", "#43a047", "#1e88e5"][j], g)
    box((0.15, 0.01, 0.5), (0.3, -0.352, 1.3), "#2b2d31", g)


@P("cart", "caddie de supermarché", 1.1, 0.5)
def _(g, p, c, t):
    m = metal(c or "#b0b6bd")
    block((0.55, 0.9, 0.45), (0, 0, 0.45), m=mat(c or "#b0b6bd", 0.4, 0.8, alpha=0.6), parent=g)
    bar((-0.28, 0.45, 0.95), (0.28, 0.45, 0.95), 0.015, "#e53935", g)
    for x in (-0.22, 0.22):
        for y in (-0.38, 0.38):
            bar((x, y, 0.06), (x, y, 0.45), 0.012, m=m, parent=g)
            sphere(0.05, (x, y, 0.05), "#222222", g)


@P("cinema_seat", "rangée de 4 fauteuils de cinéma (rouges)", 2.4, 0.5)
def _(g, p, c, t):
    for k in range(4):
        x = -0.9 + k * 0.6
        block((0.55, 0.5, 0.15), (x, 0, 0.35), c or "#b71c1c", g, bevel=0.05)
        block((0.55, 0.12, 0.6), (x, 0.22, 0.45), c or "#b71c1c", g, bevel=0.05)
        block((0.06, 0.5, 0.65), (x + 0.3, 0, 0), "#3a0a0a", g)


@P("plane_seat", "rangée de 3 sièges (avion, métro, train)", 1.6, 0.5)
def _(g, p, c, t):
    for k in range(3):
        x = -0.5 + k * 0.5
        block((0.46, 0.5, 0.14), (x, 0, 0.4), c or "#2e4a7d", g, bevel=0.05)
        block((0.46, 0.12, 0.75), (x, 0.24, 0.45), c or "#2e4a7d", g, bevel=0.05)
        block((0.2, 0.13, 0.15), (x, 0.24, 1.2), "#e3e7ec", g, bevel=0.03)
    block((1.5, 0.4, 0.4), (0, 0.05, 0), "#7d838a", g)


@P("judge_bench", "estrade de juge en bois (text)", 2.5, 0.8)
def _(g, p, c, t):
    block((2.4, 0.8, 1.3), (0, 0, 0), c or "#6b4423", g, bevel=0.02)
    block((2.5, 0.9, 0.06), (0, 0, 1.3), "#4e3019", g)
    cyl(0.07, 0.05, (0.7, 0, 1.39), "#4e3019", g)
    if t:
        text(t, 0.12, (0, -0.41, 0.9), "#e2b13c", g)


@P("news_desk", "bureau de présentateur TV (text)", 2.4, 0.5)
def _(g, p, c, t):
    block((2.4, 0.8, 0.9), (0, 0, 0), c or "#1f3c88", g, bevel=0.06)
    box((2.0, 0.01, 0.2), (0, -0.401, 0.55), m=glow("#4fc3f7", 0.8), parent=g)
    if t:
        text(t, 0.13, (0, -0.42, 0.55), "#ffffff", g, emit=1.0)


@P("podium", "pupitre d'orateur (text)", 1.3, 0.6)
def _(g, p, c, t):
    block((0.7, 0.5, 1.1), (0, 0, 0), c or "#5d4636", g, bevel=0.03)
    block((0.8, 0.55, 0.05), (0, 0, 1.1), "#3e2c1c", g, rot=(-0.2, 0, 0))
    bar((0, -0.1, 1.15), (0, -0.25, 1.4), 0.008, "#222222", g)
    sphere(0.03, (0, -0.25, 1.42), "#555555", g)
    if t:
        text(t, 0.1, (0, -0.26, 0.7), "#ffffff", g)


@P("dumbbell", "haltère (tenu)", 0.4, 0)
def _(g, p, c, t):
    cyl(0.015, 0.3, (0, 0, 0), m=metal(), parent=g, rot=(0, PI / 2, 0))
    for x in (-0.13, 0.13):
        cyl(0.06, 0.06, (x, 0, 0), c or "#222428", g, rot=(0, PI / 2, 0))


@P("gym_mat", "tapis de sport", 2.0, 0.05)
def _(g, p, c, t):
    block((1.0, 2.0, 0.05), (0, 0, 0), c or "#1e88e5", g, bevel=0.02)


@P("bench_press", "banc de musculation avec barre", 1.6, 0.6)
def _(g, p, c, t):
    block((0.35, 1.3, 0.1), (0, 0, 0.45), c or "#222428", g, bevel=0.03)
    for y in (-0.5, 0.5):
        post(0.03, 0.45, (0, y, 0), "#7d838a", g)
    for x in (-0.45, 0.45):
        post(0.025, 1.1, (x, 0.45, 0), "#7d838a", g)
    bar((-0.9, 0.45, 1.05), (0.9, 0.45, 1.05), 0.015, m=metal(), parent=g)
    for x in (-0.8, 0.8):
        cyl(0.18, 0.05, (x, 0.45, 1.05), "#222428", g, rot=(0, PI / 2, 0))


@P("pedestal", "socle de musée avec buste (text = cartel)", 1.6, 0.8)
def _(g, p, c, t):
    block((0.5, 0.5, 1.0), (0, 0, 0), "#f2f2f2", g)
    sphere(0.16, (0, 0, 1.4), c or "#d8d2c4", g, scale=(1, 0.95, 1.2))
    block((0.36, 0.22, 0.2), (0, 0, 1.0), c or "#d8d2c4", g, bevel=0.06)
    if t:
        text(t, 0.05, (0, -0.26, 0.8), "#333333", g)


# ================================================================ extérieur & ville (base au sol)
@P("house", "maison à bardage blanc, porte rouge (color)", 8.0, 1.7)
def _(g, p, c, t):
    block((8, 0.3, 3.4), (0, 0, 0), c or "#eef0f2", g)
    for i in range(15):
        box((8, 0.03, 0.025), (0, -0.16, 0.15 + i * 0.22), "#c8cdd2", g)
    block((1.1, 0.08, 2.1), (-2.6, -0.16, 0), "#b23a2e", g)
    box((1.6, 0.06, 1.6), (0.6, -0.16, 1.9), "#ffffff", g)
    for dx in (-0.37, 0.37):
        box((0.66, 0.08, 1.4), (0.6 + dx, -0.17, 1.9), "#2d343d", g)
    box((8.8, 1.4, 0.25), (0, -0.4, 3.45), "#596069", g, rot=(-0.3, 0, 0))


@P("building", "immeuble (color, floors)", 8.0, 4.0)
def _(g, p, c, t):
    floors = int(p.get("floors", 5))
    h = floors * 3.0
    block((6, 6, h), (0, 3, 0), c or "#d7c6a8", g)
    night = p.get("lit", False)
    for f in range(floors):
        for k in range(4):
            lit = night and (f * 7 + k * 3) % 5 < 3
            box((1.0, 0.05, 1.4), (-2.1 + k * 1.4, 0.0, 1.6 + f * 3.0),
                m=glow("#ffd77a", 1.5) if lit else mat("#3c4a5c", 0.2), parent=g)
    if t:
        text(t, 0.5, (0, -0.05, h - 0.5), "#ffffff", g)


@P("shop", "devanture de magasin (text = enseigne, color)", 6.0, 1.8)
def _(g, p, c, t):
    block((6, 0.3, 3.5), (0, 0, 0), "#efe6d8", g)
    block((5.6, 0.1, 2.0), (0, -0.16, 0.1), m=glass("#cfe8ff"), parent=g)
    block((6.2, 0.9, 0.3), (0, -0.45, 2.4), c or "#c0392b", g, rot=(0.25, 0, 0))
    box((4, 0.1, 0.5), (0, -0.2, 3.0), c or "#c0392b", g)
    if t:
        text(t, 0.35, (0, -0.27, 3.0), "#ffffff", g)


@P("barn", "grange rouge", 7.0, 2.0)
def _(g, p, c, t):
    block((6, 5, 3.2), (0, 2.5, 0), c or "#b03a2e", g)
    prism(6.2, 5.4, 2.0, (0, 2.5, 3.2), "#5b5f66", g, rot=(0, 0, PI / 2))
    block((2.2, 0.1, 2.4), (0, 0, 0), "#7a2a22", g)
    for a in (0.83, -0.83):
        box((0.12, 0.12, 3.1), (0, -0.07, 1.2), "#ffffff", g, rot=(0, a, 0))


@P("tree", "arbre feuillu (color)", 2.5, 1.2)
def _(g, p, c, t):
    post(0.12, 1.4, (0, 0, 0), "#7a5233", g)
    sphere(0.75, (0, 0, 1.8), c or "#4caf50", g, seg=24)
    sphere(0.5, (0.45, 0.1, 1.5), c or "#4caf50", g, seg=20)


@P("pine", "sapin (color ; neige si snow: true)", 3.0, 1.4)
def _(g, p, c, t):
    post(0.1, 0.5, (0, 0, 0), "#6b4423", g)
    for k in range(3):
        post(0.9 - k * 0.22, 1.1, (0, 0, 0.4 + k * 0.7), c or "#2e7d32", g, r2=0.0, seg=16)
        if p.get("snow"):
            post(0.45 - k * 0.11, 0.55, (0, 0, 0.95 + k * 0.7), "#ffffff", g, r2=0.0, seg=16)


@P("palm", "palmier", 4.0, 2.0)
def _(g, p, c, t):
    for k in range(8):
        cyl(0.13 - k * 0.006, 0.45, (k * 0.05, 0, 0.22 + k * 0.44), "#a47148", g, rot=(0, 0.1, 0))
    for k in range(6):
        a = 2 * PI * k / 6
        sphere(1, (0.4 + 0.8 * math.cos(a), 0.8 * math.sin(a), 3.5), c or "#3f9b4f", g,
               scale=(0.9, 0.25, 0.08), rot=(0, 0.3, a))
    for k in range(3):
        sphere(0.12, (0.35 + 0.1 * k, 0.05 * k, 3.35), "#7a5233", g, seg=12)


@P("cactus", "cactus", 2.0, 1.0)
def _(g, p, c, t):
    col = c or "#4caf50"
    capsule(0.18, 1.6, col, g, (0, 0, 1.75))
    capsule(0.1, 0.4, col, g, (0.3, 0, 1.3))
    bar((0.1, 0, 0.9), (0.3, 0, 0.9), 0.1, col, g)
    capsule(0.1, 0.3, col, g, (-0.3, 0, 1.0))
    bar((-0.1, 0, 0.7), (-0.3, 0, 0.7), 0.1, col, g)


@P("bush", "buisson", 1.2, 0.4)
def _(g, p, c, t):
    for x, z, r in ((0, 0.35, 0.45), (0.4, 0.25, 0.35), (-0.4, 0.25, 0.35)):
        sphere(r, (x, 0, z), c or "#43a047", g, seg=20)


@P("flower", "fleur (color = pétales)", 0.6, 0.3)
def _(g, p, c, t):
    post(0.012, 0.5, (0, 0, 0), "#4caf50", g)
    for k in range(6):
        a = 2 * PI * k / 6
        sphere(0.05, (0.06 * math.cos(a), -0.01, 0.5 + 0.06 * math.sin(a)), c or "#ec407a", g, scale=(1, 0.4, 1), seg=12)
    sphere(0.04, (0, -0.02, 0.5), "#fdd835", g, seg=12)


@P("rock", "rocher (color)", 1.2, 0.4)
def _(g, p, c, t):
    sphere(0.6, (0, 0, 0.2), c or "#8d8d8d", g, scale=(1.0, 0.8, 0.6), seg=10)


@P("mushroom", "champignon géant", 1.2, 0.6)
def _(g, p, c, t):
    post(0.18, 0.7, (0, 0, 0), "#f5efe0", g, r2=0.14)
    shell(1, (0, 0, 0.65), c or "#e53935", g, scale=(0.6, 0.6, 0.45), keep=lambda co: co.z > -0.1, thick=0.1)
    for a, r in ((0.3, 0.3), (2.0, 0.4), (4.0, 0.25), (5.2, 0.42)):
        sphere(0.07, (r * math.cos(a), r * math.sin(a), 0.65 + 0.42 * math.sqrt(max(0, 1 - (r / 0.6) ** 2))),
               "#ffffff", g, seg=10)


@P("fence", "clôture en bois (longueur 4 m)", 4.0, 0.5)
def _(g, p, c, t):
    for k in range(9):
        block((0.12, 0.05, 1.0), (-2 + k * 0.5, 0, 0), c or "#f5f5f5", g)
        prism(0.12, 0.05, 0.1, (-2 + k * 0.5, 0, 1.0), c or "#f5f5f5", g, rot=(0, 0, PI / 2))
    for z in (0.3, 0.75):
        box((4.2, 0.05, 0.1), (0, 0.04, z), c or "#f5f5f5", g)


@P("bench", "banc public", 1.8, 0.4)
def _(g, p, c, t):
    for k in range(3):
        block((1.6, 0.12, 0.04), (0, -0.15 + k * 0.14, 0.45), c or "#a0662f", g)
    for k in range(2):
        block((1.6, 0.04, 0.12), (0, 0.22, 0.6 + k * 0.17), c or "#a0662f", g)
    for x in (-0.7, 0.7):
        block((0.06, 0.45, 0.45), (x, 0, 0), "#333333", g)


@P("streetlight", "lampadaire de rue (allumé)", 4.0, 2.0)
def _(g, p, c, t):
    post(0.07, 4.0, (0, 0, 0), c or "#3a3f45", g)
    bar((0, 0, 3.95), (0, -0.6, 4.05), 0.05, c or "#3a3f45", g)
    box((0.35, 0.25, 0.1), (0, -0.65, 4.0), c or "#3a3f45", g)
    box((0.3, 0.2, 0.02), (0, -0.65, 3.94), m=glow("#fff1c6", 6), parent=g)


@P("traffic_light", "feu tricolore (color = feu allumé : red / orange / green)", 3.5, 1.8)
def _(g, p, c, t):
    post(0.06, 2.4, (0, 0, 0), "#3a3f45", g)
    block((0.35, 0.3, 1.0), (0, 0, 2.4), "#2b2d31", g, bevel=0.04)
    on = p.get("light", "red")
    for k, (name, col) in enumerate((("red", "#e53935"), ("orange", "#fb8c00"), ("green", "#43a047"))):
        cyl(0.11, 0.05, (0, -0.16, 3.2 - k * 0.3), m=glow(col, 3) if on == name else mat("#3a3a3a"), parent=g,
            rot=(PI / 2, 0, 0))


@P("cone", "cône de chantier", 0.8, 0.35)
def _(g, p, c, t):
    block((0.45, 0.45, 0.04), (0, 0, 0), c or "#f57c00", g)
    post(0.18, 0.7, (0, 0, 0.04), c or "#f57c00", g, r2=0.03)
    post(0.135, 0.12, (0, 0, 0.3), "#ffffff", g, r2=0.105)


@P("barrier", "barrière de chantier rouge et blanche", 2.0, 0.6)
def _(g, p, c, t):
    for x in (-0.9, 0.9):
        block((0.08, 0.5, 0.06), (x, 0, 0), "#333333", g)
        post(0.03, 1.0, (x, 0, 0), "#333333", g)
    for k in range(6):
        box((0.3, 0.05, 0.25), (-0.75 + k * 0.3, 0, 0.8), c or "#e53935" if k % 2 == 0 else "#ffffff", g)


@P("bus_shelter", "abribus (text = nom de l'arrêt)", 3.0, 1.2)
def _(g, p, c, t):
    for x in (-1.4, 1.4):
        post(0.05, 2.4, (x, 0.5, 0), "#3a3f45", g)
    block((3.0, 1.2, 0.08), (0, 0.2, 2.4), c or "#3a3f45", g)
    block((2.8, 0.03, 2.0), (0, 0.75, 0.3), m=glass(), parent=g)
    block((2.0, 0.4, 0.06), (0, 0.5, 0.45), "#a0662f", g)
    if t:
        box((1.2, 0.05, 0.25), (0, -0.4, 2.3), "#1e88e5", g)
        text(t, 0.12, (0, -0.43, 2.3), "#ffffff", g)


@P("mailbox", "boîte aux lettres jaune", 1.3, 0.8)
def _(g, p, c, t):
    post(0.04, 0.9, (0, 0, 0), "#555555", g)
    block((0.4, 0.3, 0.45), (0, 0, 0.9), c or "#ffd600", g, bevel=0.05)
    box((0.25, 0.01, 0.03), (0, -0.155, 1.25), "#333333", g)


@P("hydrant", "bouche à incendie", 0.8, 0.4)
def _(g, p, c, t):
    post(0.13, 0.6, (0, 0, 0), c or "#e53935", g)
    sphere(0.13, (0, 0, 0.6), c or "#e53935", g)
    for x in (-0.15, 0.15):
        cyl(0.05, 0.1, (x, 0, 0.42), c or "#e53935", g, rot=(0, PI / 2, 0))


@P("fountain", "fontaine de place", 3.0, 0.7)
def _(g, p, c, t):
    post(1.4, 0.5, (0, 0, 0), c or "#d6d0c4", g)
    post(1.25, 0.02, (0, 0, 0.45), "#4fa3e0", g)
    post(0.2, 1.1, (0, 0, 0.5), c or "#d6d0c4", g)
    post(0.6, 0.15, (0, 0, 1.3), c or "#d6d0c4", g)
    sphere(0.15, (0, 0, 1.6), "#bfe3ff", g)


@P("stall", "étal de marché avec auvent rayé (color) et fruits", 2.2, 1.0)
def _(g, p, c, t):
    block((2.0, 0.9, 0.85), (0, 0, 0), "#a0662f", g)
    for x in (-0.95, 0.95):
        post(0.03, 2.3, (x, -0.4, 0), "#6b4423", g)
        post(0.03, 2.3, (x, 0.4, 0), "#6b4423", g)
    for k in range(8):
        box((0.27, 1.1, 0.04), (-0.94 + k * 0.27, 0, 2.3), c or "#e53935" if k % 2 == 0 else "#ffffff", g,
            rot=(0.15, 0, 0))
    rnd = random.Random(4)
    for k in range(18):
        sphere(0.07, (-0.85 + (k % 9) * 0.21, -0.2 + (k // 9) * 0.25, 0.92),
               rnd.choice(["#e53935", "#fb8c00", "#fdd835", "#7cb342"]), g, seg=12)


@P("hay", "botte de foin", 1.3, 0.5)
def _(g, p, c, t):
    cyl(0.5, 1.2, (0, 0, 0.5), m=tex("bands_x", "#e6c35c", "#d4ad45", 25), parent=g, rot=(0, PI / 2, 0))


@P("gas_pump", "pompe à essence", 1.8, 0.9)
def _(g, p, c, t):
    block((0.6, 0.45, 1.6), (0, 0, 0), c or "#e53935", g, bevel=0.04)
    box((0.4, 0.01, 0.25), (0, -0.23, 1.25), m=glow("#dfe9ff", 0.5), parent=g)
    bar((0.31, -0.1, 1.0), (0.4, -0.2, 0.6), 0.025, "#222222", g)
    text(t or "SP95", 0.08, (0, -0.235, 0.85), "#ffffff", g)


@P("canopy", "auvent de station-service (8 × 5 m)", 8.0, 2.5)
def _(g, p, c, t):
    for x in (-3, 3):
        post(0.15, 4.0, (x, 0, 0), "#d9dde2", g)
    block((8, 5, 0.6), (0, 0, 4.0), c or "#ffffff", g)
    box((8.02, 5.02, 0.15), (0, 0, 4.35), "#e53935", g)
    box((7.5, 4.5, 0.02), (0, 0, 3.99), m=glow("#ffffff", 2), parent=g)


@P("goal", "cage de foot", 7.5, 1.2)
def _(g, p, c, t):
    for x in (-3.66, 3.66):
        post(0.06, 2.44, (x, 0, 0), "#ffffff", g)
    bar((-3.66, 0, 2.44), (3.66, 0, 2.44), 0.06, "#ffffff", g)
    block((7.3, 0.02, 2.4), (0, 1.5, 0), m=mat("#ffffff", alpha=0.25), parent=g)


@P("hoop", "panier de basket", 3.5, 2.0)
def _(g, p, c, t):
    post(0.08, 3.0, (0, 0.6, 0), "#3a3f45", g)
    box((1.8, 0.05, 1.05), (0, 0.55, 3.2), "#ffffff", g)
    torus(0.23, 0.015, (0, 0.25, 3.05), c or "#ff6d00", g)


@P("swing", "balançoire", 2.4, 1.2)
def _(g, p, c, t):
    for x in (-1.1, 1.1):
        bar((x, -0.6, 0), (x, 0, 2.2), 0.05, c or "#e53935", g)
        bar((x, 0.6, 0), (x, 0, 2.2), 0.05, c or "#e53935", g)
    bar((-1.1, 0, 2.2), (1.1, 0, 2.2), 0.05, c or "#e53935", g)
    for x in (-0.25, 0.25):
        bar((x, 0, 2.2), (x, 0, 0.5), 0.01, "#555555", g)
    block((0.6, 0.2, 0.04), (0, 0, 0.48), "#1e88e5", g)


@P("slide", "toboggan", 3.0, 1.0)
def _(g, p, c, t):
    for x in (-0.3, 0.3):
        post(0.04, 1.6, (x, 1.0, 0), "#9aa0a6", g)
    block((0.7, 0.7, 0.06), (0, 1.0, 1.6), "#1e88e5", g)
    box((0.6, 2.2, 0.05), (0, -0.2, 0.85), c or "#fdd835", g, rot=(-0.72, 0, 0))
    for k in range(5):
        bar((-0.3, 1.35, 0.3 * k), (0.3, 1.35, 0.3 * k), 0.02, "#9aa0a6", g)


@P("parasol", "parasol de plage rayé", 2.4, 1.2)
def _(g, p, c, t):
    post(0.03, 2.2, (0, 0, 0), "#f5f5f5", g)
    for k in range(8):
        a = 2 * PI * k / 8
        prism(0.01, 0.75, 0.35, (0.6 * math.cos(a + 0.39), 0.6 * math.sin(a + 0.39), 1.85),
              c or "#e53935" if k % 2 == 0 else "#ffffff", g, rot=(0, 0, a + 0.39 + PI / 2))
    shell(1, (0, 0, 1.9), c or "#e53935", g, scale=(1.1, 1.1, 0.35), keep=lambda co: co.z > 0.1)


@P("sandcastle", "château de sable", 1.2, 0.4)
def _(g, p, c, t):
    col = c or "#e3c58b"
    block((0.9, 0.9, 0.35), (0, 0, 0), col, g)
    for x in (-0.4, 0.4):
        for y in (-0.4, 0.4):
            post(0.15, 0.6, (x, y, 0), col, g)
            post(0.16, 0.2, (x, y, 0.6), col, g, r2=0.0, seg=12)


@P("tent", "tente de camping (color)", 2.4, 0.8)
def _(g, p, c, t):
    prism(2.2, 2.0, 1.5, (0, 0.3, 0), c or "#43a047", g, rot=(0, 0, PI / 2))
    prism(0.02, 0.8, 1.0, (0, -0.71, 0), "#1b1b1b", g, rot=(0, 0, PI / 2))


@P("campfire", "feu de camp", 1.0, 0.3)
def _(g, p, c, t):
    for a in (0, 1.0, 2.1):
        box((0.8, 0.1, 0.1), (0, 0, 0.06), "#6b4423", g, rot=(0, 0, a))
    for r, h, col in ((0.25, 0.7, "#ff6d00"), (0.15, 0.5, "#ffd600")):
        post(r, h, (0, 0, 0.05), m=glow(col, 4), parent=g, r2=0.0, seg=10)
    from .geo import lamp
    lamp("POINT", 150, (0, 0, 0.6), "#ff9a3c", g)


@P("snowman", "bonhomme de neige", 1.8, 0.9)
def _(g, p, c, t):
    for z, r in ((0.4, 0.45), (1.05, 0.33), (1.55, 0.24)):
        sphere(r, (0, 0, z), "#ffffff", g)
    cyl(0.04, 0.25, (0, -0.32, 1.55), "#f0812a", g, r2=0.0, rot=(PI / 2, 0, 0))
    for x in (-0.08, 0.08):
        sphere(0.025, (x, -0.21, 1.63), "#111111", g)
    post(0.16, 0.25, (0, 0, 1.73), c or "#222222", g)
    post(0.25, 0.02, (0, 0, 1.73), c or "#222222", g)


@P("snow_pile", "tas de neige", 2.0, 0.3)
def _(g, p, c, t):
    sphere(1, (0, 0, 0), "#ffffff", g, scale=(1.0, 0.8, 0.5))


@P("pond", "mare (rayon 2 m)", 4.0, 0)
def _(g, p, c, t):
    cyl(2.0, 0.02, (0, 0, 0.01), m=mat(c or "#4fa3e0", 0.05), parent=g)
    torus(2.0, 0.12, (0, 0, 0.02), "#8d8d8d", g)


@P("duck", "canard jaune", 0.5, 0.2)
def _(g, p, c, t):
    sphere(0.18, (0, 0.05, 0.15), c or "#fdd835", g, scale=(1, 1.3, 0.8))
    sphere(0.11, (0, -0.15, 0.32), c or "#fdd835", g)
    box((0.1, 0.1, 0.03), (0, -0.27, 0.3), "#fb8c00", g, bevel=0.01)
    for x in (-0.05, 0.05):
        sphere(0.018, (x, -0.24, 0.36), "#111111", g)


@P("fish", "poisson (color)", 0.5, 0)
def _(g, p, c, t):
    sphere(0.18, (0, 0, 0), c or "#ff8f00", g, scale=(1.2, 0.5, 0.8))
    prism(0.04, 0.2, 0.2, (0.28, 0, -0.1), c or "#ff8f00", g, rot=(0, -PI / 2, 0))
    sphere(0.03, (-0.12, -0.08, 0.04), "#111111", g)


@P("seaweed", "algues", 1.5, 0.7)
def _(g, p, c, t):
    for k in range(5):
        x = -0.3 + k * 0.15
        for j in range(5):
            sphere(0.07, (x + 0.05 * math.sin(j * 1.3 + k), 0, 0.15 + j * 0.25), c or "#2e7d32", g, scale=(0.6, 0.4, 1.8),
                   seg=10)


@P("boat", "barque (color)", 3.0, 0.4)
def _(g, p, c, t):
    sphere(1, (0, 0, 0.35), c or "#e53935", g, scale=(1.5, 0.6, 0.4))
    block((0.8, 0.6, 0.06), (0, 0, 0.35), "#a0662f", g)


@P("car", "voiture (color)", 2.0, 0.6)
def _(g, p, c, t):
    body = c or "#e74c3c"
    box((1.8, 0.9, 0.45), (0, 0, 0.45), body, g, bevel=0.12)
    box((1.0, 0.85, 0.4), (-0.1, 0, 0.85), body, g, bevel=0.12)
    box((0.95, 0.87, 0.3), (-0.1, 0, 0.86), "#2d343d", g, bevel=0.05)
    for x in (-0.6, 0.6):
        for y in (-0.42, 0.42):
            cyl(0.2, 0.12, (x, y, 0.2), "#1b1b1b", g, rot=(PI / 2, 0, 0))
    for y in (-0.3, 0.3):
        sphere(0.07, (0.9, y, 0.5), m=glow("#fff8d0", 2), parent=g)


@P("bus", "bus (color, text = destination)", 10.0, 1.5)
def _(g, p, c, t):
    block((9, 2.5, 2.8), (0, 0, 0.35), c or "#1e88e5", g, bevel=0.15)
    for k in range(6):
        box((1.2, 2.52, 0.9), (-3.4 + k * 1.4, 0, 2.2), "#2d343d", g)
    box((0.05, 2.0, 1.2), (4.52, 0, 2.0), "#2d343d", g)
    for x in (-3, 3):
        for y in (-1.2, 1.2):
            cyl(0.45, 0.3, (x, y, 0.45), "#1b1b1b", g, rot=(PI / 2, 0, 0))
    if t:
        text(t, 0.3, (4.53, 0, 2.85), "#ffd600", g, rot=(PI / 2, 0, PI / 2), emit=1.0)


@P("truck", "camion (color)", 6.0, 1.5)
def _(g, p, c, t):
    block((4.0, 2.2, 2.6), (-0.8, 0, 0.5), c or "#ffffff", g, bevel=0.05)
    block((1.6, 2.2, 1.8), (2.2, 0, 0.5), "#e53935", g, bevel=0.15)
    box((0.05, 1.8, 0.7), (3.01, 0, 1.75), "#2d343d", g)
    for x in (-2.2, -1.2, 2.2):
        for y in (-1.05, 1.05):
            cyl(0.45, 0.3, (x, y, 0.45), "#1b1b1b", g, rot=(PI / 2, 0, 0))
    if t:
        text(t, 0.4, (-0.8, -1.11, 1.8), "#e53935", g)


@P("tractor", "tracteur", 3.0, 1.2)
def _(g, p, c, t):
    col = c or "#43a047"
    block((2.0, 1.0, 0.8), (0, 0, 0.6), col, g, bevel=0.08)
    block((0.9, 1.0, 1.0), (-0.5, 0, 1.4), "#2d343d", g, bevel=0.05)
    for x, r in ((-0.6, 0.65), (0.7, 0.4)):
        for y in (-0.6, 0.6):
            cyl(r, 0.3, (x, y, r), "#1b1b1b", g, rot=(PI / 2, 0, 0))
            cyl(r * 0.5, 0.32, (x, y, r), "#fdd835", g, rot=(PI / 2, 0, 0))
    post(0.05, 0.6, (0.7, 0, 1.4), "#333333", g)


@P("bicycle", "vélo", 1.8, 0.5)
def _(g, p, c, t):
    for x in (-0.55, 0.55):
        torus(0.33, 0.025, (x, 0, 0.35), "#222222", g, rot=(PI / 2, 0, 0))
    col = c or "#e53935"
    bar((-0.55, 0, 0.35), (0, 0, 0.35), 0.02, col, g)
    bar((0, 0, 0.35), (-0.15, 0, 0.8), 0.02, col, g)
    bar((-0.15, 0, 0.8), (0.4, 0, 0.8), 0.02, col, g)
    bar((0.4, 0, 0.8), (0.55, 0, 0.35), 0.02, col, g)
    bar((-0.55, 0, 0.35), (-0.15, 0, 0.8), 0.02, col, g)
    box((0.2, 0.08, 0.04), (-0.15, 0, 0.85), "#111111", g, bevel=0.02)
    bar((0.4, -0.25, 1.0), (0.4, 0.25, 1.0), 0.015, "#222222", g)


@P("scooter", "trottinette électrique", 1.2, 0.5)
def _(g, p, c, t):
    block((0.9, 0.18, 0.06), (0, 0, 0.1), c or "#2b2d31", g, bevel=0.02)
    for x in (-0.45, 0.45):
        cyl(0.1, 0.06, (x, 0, 0.1), "#111111", g, rot=(PI / 2, 0, 0))
    bar((0.42, 0, 0.12), (0.4, 0, 1.1), 0.02, c or "#2b2d31", g)
    bar((0.4, -0.25, 1.1), (0.4, 0.25, 1.1), 0.02, c or "#2b2d31", g)


@P("airplane", "avion de ligne (garé)", 20.0, 3.0)
def _(g, p, c, t):
    col = c or "#ffffff"
    cyl(1.6, 18, (0, 0, 2.6), col, g, rot=(0, PI / 2, 0))
    sphere(1.6, (9, 0, 2.6), col, g, scale=(1.5, 1, 1))
    cyl(1.6, 3, (-10.5, 0, 2.9), col, g, r2=0.4, rot=(0, -PI / 2, 0))
    box((4, 20, 0.3), (0, 0, 2.2), col, g, bevel=0.1)
    box((2.5, 0.3, 3.0), (-11, 0, 4.4), c or "#1e88e5", g, bevel=0.1)
    for k in range(12):
        sphere(0.2, (-6 + k * 1.1, -1.55, 3.0), "#2d343d", g, scale=(1, 0.3, 1.2), seg=12)
    for y in (-4, 4):
        cyl(0.7, 2.5, (1, y, 1.4), "#b0b6bd", g, rot=(0, PI / 2, 0))


@P("helicopter", "hélicoptère", 8.0, 1.5)
def _(g, p, c, t):
    sphere(1, (0, 0, 1.4), c or "#e53935", g, scale=(2.0, 1.1, 1.1))
    cyl(0.3, 4, (-3, 0, 1.6), c or "#e53935", g, r2=0.15, rot=(0, PI / 2, 0))
    box((8, 0.3, 0.05), (0, 0, 2.7), "#333333", g)
    post(0.08, 0.3, (0, 0, 2.4), "#333333", g)
    for y in (-0.8, 0.8):
        bar((-1, y, 0.1), (1.2, y, 0.1), 0.05, "#333333", g)
    sphere(0.85, (0.9, 0, 1.5), "#2d343d", g, scale=(1, 1.1, 0.8))


@P("train", "train / TGV (color)", 14.0, 1.8)
def _(g, p, c, t):
    col = c or "#f2f4f5"
    block((12, 2.8, 3.2), (-1, 0, 0.4), col, g, bevel=0.3)
    sphere(1, (5.0, 0, 1.9), col, g, scale=(2.5, 1.4, 1.5))
    box((12, 2.82, 0.4), (-1, 0, 1.2), c or "#1e3a8a", g)
    for k in range(7):
        box((1.2, 2.84, 0.8), (-6 + k * 1.6, 0, 2.5), "#2d343d", g)


@P("rails", "voie ferrée (longueur 30 m, axe X)", 30.0, 0)
def _(g, p, c, t):
    for k in range(50):
        block((0.25, 2.6, 0.12), (-15 + k * 0.6, 0, 0), "#6b4423", g)
    for y in (-0.72, 0.72):
        block((30, 0.08, 0.15), (0, y, 0.12), m=metal("#8d949b"), parent=g)


@P("rocket", "fusée", 6.0, 3.0)
def _(g, p, c, t):
    post(0.7, 4.0, (0, 0, 0.8), c or "#f5f5f5", g)
    post(0.7, 1.6, (0, 0, 4.8), c or "#f5f5f5", g, r2=0.0)
    for a in range(3):
        an = 2 * PI * a / 3
        box((0.1, 0.9, 1.3), (0.75 * math.cos(an), 0.75 * math.sin(an), 1.3), "#e53935", g, rot=(0, 0, an + PI / 2))
    cyl(0.3, 0.1, (0, -0.68, 3.6), "#4fc3f7", g, rot=(PI / 2, 0, 0))
    post(0.5, 0.8, (0, 0, 0), "#555555", g, r2=0.7)
    if t:
        text(t, 0.3, (0, -0.72, 2.5), "#e53935", g, rot=(PI / 2, 0, 0))


@P("ufo", "soucoupe volante (z = altitude)", 4.0, 0)
def _(g, p, c, t):
    sphere(1, (0, 0, 0), m=metal(c or "#b0b6bd"), parent=g, scale=(2.0, 2.0, 0.35))
    sphere(0.8, (0, 0, 0.25), m=glass("#9be7ff"), parent=g, scale=(1, 1, 0.7))
    for k in range(8):
        a = 2 * PI * k / 8
        sphere(0.12, (1.75 * math.cos(a), 1.75 * math.sin(a), -0.05), m=glow("#76ff03", 4), parent=g, seg=10)
    post(0.9, 3.0, (0, 0, -3.0), m=mat("#c6ff00", emit=0.6, alpha=0.2), parent=g, r2=0.4)


@P("crane", "grue de chantier", 14.0, 6.0)
def _(g, p, c, t):
    col = c or "#fbc02d"
    block((1.2, 1.2, 12), (0, 0, 0), col, g)
    block((14, 1.0, 1.0), (3, 0, 12), col, g)
    block((1.5, 1.5, 1.4), (0, 0, 12.2), "#455a64", g)
    bar((8, 0, 12), (8, 0, 7), 0.03, "#333333", g)
    block((0.8, 0.8, 0.5), (8, 0, 6.5), "#e53935", g)


@P("bricks", "palette de briques", 1.2, 0.4)
def _(g, p, c, t):
    block((1.1, 1.1, 0.12), (0, 0, 0), "#a0662f", g)
    for i in range(4):
        for j in range(3):
            block((0.5, 0.33, 0.15), (-0.27 + (i % 2) * 0.54, -0.35 + j * 0.35, 0.12 + (i // 2) * 0.16), c or "#b5543b", g,
                  bevel=0.01)


@P("tower", "tour de contrôle", 12.0, 6.0)
def _(g, p, c, t):
    post(1.2, 10, (0, 0, 0), c or "#e8e2d6", g)
    post(2.2, 2.0, (0, 0, 10), m=glass("#9be7ff"), parent=g, seg=8)
    post(2.4, 0.4, (0, 0, 12), "#455a64", g, seg=8)


@P("planet", "planète avec anneau (color ; z = altitude)", 6.0, 0)
def _(g, p, c, t):
    sphere(2.5, (0, 0, 0), m=tex("bands_z", c or "#f6c177", "#d99a4e", 2.0), parent=g)
    torus(3.8, 0.4, (0, 0, 0), "#e7d3a8", g, rot=(1.2, 0.3, 0))


@P("earth", "Terre vue de l'espace (z = altitude)", 5.0, 0)
def _(g, p, c, t):
    sphere(2.0, (0, 0, 0), "#2e86de", g)
    for a, b, r in ((0.3, 0.4, 0.9), (2.0, -0.2, 0.7), (4.0, 0.6, 0.8)):
        sphere(r, (1.75 * math.cos(a) * math.cos(b), 1.75 * math.sin(a) * math.cos(b), 1.75 * math.sin(b)), "#3fa34d", g,
               scale=(1, 1, 0.4), rot=(b, 0, a))


@P("sun", "soleil souriant (z = altitude)", 3.0, 0)
def _(g, p, c, t):
    sphere(1.0, (0, 0, 0), m=glow(c or "#ffd54f", 3), parent=g)
    for k in range(12):
        a = 2 * PI * k / 12
        cyl(0.15, 0.6, (1.4 * math.cos(a), 0, 1.4 * math.sin(a)), m=glow(c or "#ffd54f", 3), parent=g,
            rot=(0, PI / 2 - a, 0), r2=0.0, seg=8)


@P("moon", "lune (z = altitude)", 2.0, 0)
def _(g, p, c, t):
    sphere(1.0, (0, 0, 0), m=glow(c or "#f5f3dc", 1.2), parent=g)
    for x, z in ((0.3, 0.2), (-0.35, -0.3), (0.1, -0.5)):
        sphere(0.18, (x, -0.9, z), "#d6d3b8", g, scale=(1, 0.3, 1))


@P("cloud", "nuage (z = altitude)", 3.0, 0)
def _(g, p, c, t):
    for x, z, r in ((0, 0, 0.7), (0.8, -0.1, 0.55), (-0.8, -0.1, 0.55), (0.35, 0.35, 0.5)):
        sphere(r, (x, 0, z), c or "#ffffff", g, seg=20)


@P("star", "étoile dorée (z = altitude)", 1.0, 0)
def _(g, p, c, t):
    m = glow(c or "#ffd54f", 2)
    for k in range(5):
        a = 2 * PI * k / 5 + PI / 2
        prism(0.12, 0.08, 0.45, (0, 0, 0), m=m, parent=g, rot=(PI / 2, a - PI / 2, 0))
    sphere(0.15, (0, 0, 0), m=m, parent=g, scale=(1, 0.5, 1))


@P("volcano", "volcan avec lave", 30.0, 6.0)
def _(g, p, c, t):
    post(14, 10, (0, 0, 0), c or "#5d4037", g, r2=2.5, seg=24)
    post(2.4, 0.3, (0, 0, 9.8), m=glow("#ff5722", 4), parent=g)
    for k in range(4):
        a = -PI / 2 + (k - 1.5) * 0.35
        bar((2.3 * math.cos(a), 2.3 * math.sin(a), 9.9), (9 * math.cos(a), 9 * math.sin(a), 3.5), 0.35,
            m=glow("#ff6d00", 3), parent=g, seg=10)


@P("mountain", "montagne enneigée", 30.0, 6.0)
def _(g, p, c, t):
    post(12, 14, (0, 0, 0), c or "#78909c", g, r2=0.0, seg=10)
    post(4.3, 5, (0, 0, 9.0), "#ffffff", g, r2=0.0, seg=10)


@P("flag", "drapeau sur mât (color, text)", 3.0, 1.8)
def _(g, p, c, t):
    post(0.03, 3.0, (0, 0, 0), "#9aa0a6", g)
    cols = p.get("colors", ["#1e3a8a", "#ffffff", "#e53935"]) if not c else [c]
    w = 1.2 / len(cols)
    for k, col in enumerate(cols):
        box((w, 0.02, 0.8), (0.05 + w / 2 + k * w, 0, 2.55), col, g)
    if t:
        text(t, 0.15, (0.65, -0.02, 2.55), "#111111", g)


@P("gnome", "nain de jardin", 0.9, 0.4)
def _(g, p, c, t):
    post(0.17, 0.4, (0, 0, 0), "#1e88e5", g, r2=0.13)
    sphere(0.13, (0, 0, 0.5), "#f1c7a3", g)
    sphere(1, (0, -0.06, 0.43), "#ffffff", g, scale=(0.12, 0.1, 0.12))
    post(0.14, 0.35, (0, 0, 0.58), c or "#e53935", g, r2=0.0)


@P("tombstone", "pierre tombale (text) — pour l'humour noir léger", 1.2, 0.5)
def _(g, p, c, t):
    block((0.7, 0.2, 0.8), (0, 0, 0), c or "#9e9e9e", g, bevel=0.03)
    cyl(0.35, 0.2, (0, 0, 0.8), c or "#9e9e9e", g, rot=(PI / 2, 0, 0))
    if t:
        text(t, 0.1, (0, -0.11, 0.6), "#424242", g)


@P("ladder", "échelle", 2.5, 1.2)
def _(g, p, c, t):
    for x in (-0.25, 0.25):
        bar((x, 0.3, 0), (x, 0, 2.4), 0.03, c or "#b0b6bd", g)
    for k in range(7):
        z = 0.3 + k * 0.32
        y = 0.3 - z / 2.4 * 0.3
        bar((-0.25, y, z), (0.25, y, z), 0.02, c or "#b0b6bd", g)


@P("door", "porte seule dans son cadre (color, text)", 2.2, 1.1)
def _(g, p, c, t):
    block((1.1, 0.12, 2.2), (0, 0.05, 0), "#f5f5f5", g)
    block((0.95, 0.05, 2.1), (0, -0.02, 0), c or "#8a5a3b", g)
    sphere(0.04, (0.35, -0.07, 1.05), "#d9c27a", g)
    if t:
        box((0.4, 0.02, 0.15), (0, -0.05, 1.7), "#ffffff", g)
        text(t, 0.06, (0, -0.065, 1.7), "#222222", g)


@P("radar", "radar routier (rayures jaune et noir)", 0.8, 0)
def _(g, p, c, t):
    box((0.55, 0.28, 0.8), (0, 0, 0), c or "#b9bec4", g, bevel=0.03)
    n = 8
    for k in range(n):
        col = "#f2c40f" if k % 2 == 0 else "#151515"
        for z in (0.33, -0.33):
            box((0.5 / n, 0.02, 0.05), (-0.25 + 0.5 / n * (k + 0.5), -0.145, z), col, g)
        for x in (0.24, -0.24):
            box((0.03, 0.02, 0.66 / n), (x, -0.145, -0.33 + 0.66 / n * (k + 0.5)), col, g)
    box((0.12, 0.03, 0.12), (-0.08, -0.15, 0.12), "#202020", g)
    box((0.12, 0.03, 0.12), (0.1, -0.15, -0.02), "#202020", g)
    cyl(0.04, 0.03, (-0.08, -0.17, 0.12), "#9ad0ff", g, rot=(PI / 2, 0, 0))


@P("speed_camera", "radar routier sur poteau ; base au sol", 3.0, 1.5)
def _(g, p, c, t):
    post(0.07, 1.8, (0, 0.05, 0), "#9aa0a6", g)
    PROPS["radar"][0](empty("r", g, (0, 0, 2.2)), p, c, t)


@P("spotlight", "projecteur de studio (allumé, orienté vers −Y)", 2.0, 1.0)
def _(g, p, c, t):
    for a in (0, 2.1, 4.2):
        bar((0, 0, 1.5), (0.4 * math.cos(a), 0.4 * math.sin(a), 0), 0.02, "#222222", g)
    cyl(0.2, 0.4, (0, 0, 1.7), "#222222", g, rot=(PI / 2 - 0.3, 0, 0))
    cyl(0.17, 0.02, (0, -0.2, 1.64), m=glow("#fffbe6", 5), parent=g, rot=(PI / 2 - 0.3, 0, 0))


@P("treasure", "coffre au trésor ouvert plein d'or", 1.0, 0.4)
def _(g, p, c, t):
    block((0.8, 0.5, 0.45), (0, 0, 0), c or "#8a5a3b", g, bevel=0.02)
    for x in (-0.3, 0.3):
        block((0.06, 0.52, 0.46), (x, 0, 0), "#d9c27a", g)
    sphere(1, (0, 0, 0.45), m=mat("#e2b13c", 0.3, 1.0), parent=g, scale=(0.37, 0.22, 0.12))
    box((0.8, 0.08, 0.45), (0, 0.3, 0.65), c or "#8a5a3b", g, rot=(-0.4, 0, 0))
