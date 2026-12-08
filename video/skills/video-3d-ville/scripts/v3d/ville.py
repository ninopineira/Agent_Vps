"""Univers « ville » : personnages en blocs, foule, boulevard haussmannien (jour / nuit), chambre, accessoires.
S'enregistre dans les catalogues PROPS / SETS au moment de l'import (voir scene3d.py)."""
import math
import random

import bpy

from .geo import PI, bar, block, box, cyl, empty, glow, kf, lamp, mat, post, prism, sphere, tex, text, torus
from .props import P, build_prop
from .sets import S, put, room

SKINS = ["#f3d2b3", "#e8b98f", "#c68c5c", "#a0673d", "#7a4a2a", "#5a3520"]
SHIRTS = ["#f4c20d", "#e53935", "#1e88e5", "#43a047", "#fb8c00", "#8e24aa", "#00acc1", "#f06292", "#ffffff",
          "#1a237e", "#2e7d32", "#ff7043"]
PANTS = ["#1f3f8f", "#26324a", "#2f2f35", "#3949ab", "#5d4037", "#2e7d32", "#6a1b9a"]
HAIRS = ["#1b1410", "#3b2416", "#6b3e1f", "#b5651d", "#d9c27a", "#e8e8e8", "#c0392b"]


# ================================================================ personnage en blocs
def bloc_face(J, head, cz, hs, spec):
    """Visage dessiné à plat sur l'avant (−Y) d'une tête cubique : yeux ovales, joues roses, sourire."""
    fy = -0.25 * hs - 0.004
    big = spec.get("eyes") == "big"
    J["eyes"], J["brows"] = [], []
    eye_r = (0.07 if big else 0.04) * hs
    for sx in (1, -1):
        ex = sx * (0.12 if big else 0.11) * hs
        e = empty("eye", head, (ex, fy, cz + 0.03 * hs))
        if big:
            sphere(1, (0, 0, 0), "#ffffff", e, scale=(eye_r, 0.02 * hs, eye_r * 1.15))
            sphere(eye_r * 0.5, (0, -0.016 * hs, -eye_r * 0.1), "#111111", e, scale=(1, 0.35, 1))
            sphere(eye_r * 0.16, (eye_r * 0.2, -0.026 * hs, eye_r * 0.25), "#ffffff", e, scale=(1, 0.4, 1))
        else:
            sphere(1, (0, 0, 0), "#121212", e, scale=(0.034 * hs, 0.012 * hs, 0.048 * hs))
            sphere(0.011 * hs, (0.01 * hs, -0.009 * hs, 0.018 * hs), "#ffffff", e)
        J["eyes"].append(e)
        b = box((0.09 * hs, 0.012, 0.018 * hs), (ex, fy - 0.003, cz + (0.15 if big else 0.12) * hs),
                spec.get("brow_color", "#1b1410"), head, bevel=0.006)
        J["brows"].append(b)
    J["brow_z"] = {b.name: b.location.z for b in J["brows"]}
    J["eye_r"] = eye_r
    if spec.get("blush", True):
        for sx in (1, -1):
            sphere(1, (sx * 0.17 * hs, fy + 0.002, cz - 0.045 * hs), "#ef8f8f", head,
                   scale=(0.042 * hs, 0.006, 0.024 * hs))
    J["mouth"] = empty("mouth", head, (0, fy - 0.002, cz - 0.085 * hs))
    torus(0.04 * hs, 0.0065 * hs, (0, 0, 0.012 * hs), "#121212", J["mouth"], rot=(-PI / 2, 0, 0), arc=0.5)
    sphere(1, (0, 0.002, 0.004 * hs), "#3a1a1c", J["mouth"], scale=(0.03 * hs, 0.006, 0.005 * hs))


def bloc_hair(J, head, cz, hs, spec):
    hair = spec.get("hair", "flat")
    hc = spec.get("hair_color", "#1b1410")
    hw, top = 0.58 * hs, cz + 0.25 * hs
    if hair in ("flat", "bun", "long", "curly"):
        box((hw, 0.53 * hs, 0.17 * hs), (0, 0.01, top - 0.035 * hs), hc, head, bevel=0.06 * hs)
        box((hw, 0.12 * hs, 0.36 * hs), (0, 0.21 * hs, cz + 0.06 * hs), hc, head, bevel=0.05 * hs)
    if hair == "bun":
        sphere(0.13 * hs, (0, 0.06 * hs, top + 0.1 * hs), hc, head)
    if hair == "long":
        for sx in (1, -1):
            box((0.09 * hs, 0.5 * hs, 0.5 * hs), (sx * 0.285 * hs, 0.02, cz - 0.02 * hs), hc, head, bevel=0.04 * hs)
        box((0.6 * hs, 0.12 * hs, 0.62 * hs), (0, 0.24 * hs, cz - 0.08 * hs), hc, head, bevel=0.05 * hs)
    if hair in ("afro", "curly"):
        rnd = random.Random(len(J["id"]))
        n = 14 if hair == "afro" else 8
        for k in range(n):
            a = 2 * PI * k / n
            r = (0.3 if hair == "afro" else 0.22) * hs
            sphere((0.13 if hair == "afro" else 0.09) * hs,
                   (math.cos(a) * r * 0.9, math.sin(a) * r * 0.8 + 0.04 * hs, top + rnd.uniform(-0.02, 0.06) * hs),
                   hc, head, seg=16)
        if hair == "afro":
            sphere(0.3 * hs, (0, 0.05 * hs, top + 0.06 * hs), hc, head, seg=20)
    if hair == "cap":
        hc = spec.get("hat_color", "#c0392b")
        box((hw + 0.01, 0.54 * hs, 0.16 * hs), (0, 0.01, top - 0.02 * hs), hc, head, bevel=0.06 * hs)
        box((0.5 * hs, 0.22 * hs, 0.03 * hs), (0, -0.33 * hs, top - 0.08 * hs), hc, head, bevel=0.012)
    if hair == "beanie":
        hc = spec.get("hat_color", "#f06292")
        box((hw + 0.02, 0.54 * hs, 0.2 * hs), (0, 0.01, top), hc, head, bevel=0.08 * hs)
        sphere(0.07 * hs, (0, 0, top + 0.13 * hs), hc, head)


def bloc_extras(J, head, spine, cz, hs, spec):
    ex = spec.get("extras", [])
    fy = -0.25 * hs
    top = cz + 0.25 * hs
    if "glasses" in ex or "sunglasses" in ex:
        dark = "sunglasses" in ex
        for e in J["eyes"]:
            p = (e.location.x, fy - 0.012, e.location.z)
            box((0.12 * hs, 0.012, 0.09 * hs), p, "#111111" if dark else "#f4f4f4", head)
            if not dark:
                box((0.1 * hs, 0.014, 0.07 * hs), p, "#ffffff", head)
                torus(0.055 * hs, 0.008 * hs, (p[0], p[1] - 0.004, p[2]), "#111111", head, rot=(PI / 2, 0, 0))
        box((0.05 * hs, 0.012, 0.012), (0, fy - 0.014, J["eyes"][0].location.z), "#111111", head)
    if "mustache" in ex:
        box((0.16 * hs, 0.02, 0.04 * hs), (0, fy - 0.01, cz - 0.045 * hs), spec.get("beard_color", "#1b1410"),
            head, bevel=0.015)
    if "milk" in ex:  # moustache de lait
        for k, x in enumerate((-0.12, -0.06, 0.0, 0.06, 0.12)):
            sphere((0.038 if k % 2 else 0.045) * hs, (x * hs, fy - 0.01, cz - 0.05 * hs), "#fbfbf7", head,
                   scale=(1.1, 0.5, 0.9))
    if "antennae" in ex:  # cafard
        for sx in (1, -1):
            pts = [(sx * 0.1 * hs, 0.0, top), (sx * 0.16 * hs, 0.05 * hs, top + 0.3 * hs),
                   (sx * 0.3 * hs, 0.12 * hs, top + 0.55 * hs)]
            for a, b in zip(pts, pts[1:]):
                bar(a, b, 0.014 * hs, "#1d1410", head)
    if "toque" in ex:  # casquette blanche de laitier / marin
        box((0.62 * hs, 0.56 * hs, 0.14 * hs), (0, 0.0, top + 0.03 * hs), "#111111", head, bevel=0.04 * hs)
        sphere(1, (0, 0.02, top + 0.15 * hs), "#ffffff", head, scale=(0.36 * hs, 0.33 * hs, 0.11 * hs))
        box((0.42 * hs, 0.16 * hs, 0.025 * hs), (0, -0.33 * hs, top - 0.01 * hs), "#111111", head, bevel=0.01)
    if "crown" in ex:
        build_prop({"type": "crown"}, head).location = (0, 0, top + 0.02)
    if "headphones" in ex:
        torus(0.32 * hs, 0.025 * hs, (0, 0, cz + 0.05 * hs), "#222222", head, rot=(0, PI / 2, 0), arc=0.5)
        for sx in (1, -1):
            box((0.08 * hs, 0.16 * hs, 0.18 * hs), (sx * 0.31 * hs, 0, cz), "#222222", head, bevel=0.03)
    if "bowtie" in ex:
        for sx in (1, -1):
            prism(0.08, 0.04, 0.09, (sx * 0.045, -0.2, 0.57), spec.get("tie", "#111111"), spine,
                  rot=(0, sx * PI / 2, 0))
    if "beret" in ex:
        sphere(1, (0.04 * hs, 0.02, top + 0.02 * hs), spec.get("hat_color", "#c62828"), head,
               scale=(0.34 * hs, 0.32 * hs, 0.09 * hs), rot=(0, 0.18, 0))
        cyl(0.02 * hs, 0.06 * hs, (0.04 * hs, 0.02, top + 0.11 * hs), spec.get("hat_color", "#c62828"), head)
    if "tophat" in ex:
        cyl(0.42 * hs, 0.03 * hs, (0, 0, top + 0.01 * hs), "#111111", head)
        cyl(0.27 * hs, 0.42 * hs, (0, 0, top + 0.22 * hs), "#111111", head)
        cyl(0.275 * hs, 0.07 * hs, (0, 0, top + 0.07 * hs), spec.get("hat_color", "#c62828"), head)
    if "beard" in ex:
        box((0.5 * hs, 0.06, 0.13 * hs), (0, fy - 0.01, cz - 0.19 * hs), spec.get("beard_color", "#3b2416"), head,
            bevel=0.04 * hs)
        for sx in (1, -1):
            box((0.07 * hs, 0.06, 0.2 * hs), (sx * 0.22 * hs, fy - 0.01, cz - 0.1 * hs),
                spec.get("beard_color", "#3b2416"), head, bevel=0.025 * hs)
    if "sash" in ex:  # écharpe tricolore de maire
        for k, col in enumerate(("#1e3a8a", "#ffffff", "#e53935")):
            box((0.075, 0.02, 0.95), (-0.075 + k * 0.075, -0.2, 0.3), col, spine, rot=(0, 0.75, 0))
    if "buttons" in ex:
        for z in (0.12, 0.25, 0.38):
            for sx in (1, -1):
                cyl(0.025, 0.02, (sx * 0.12, -0.195, z), "#c9b98a", spine, rot=(PI / 2, 0, 0))


def build_bloc(J, spec, sit):
    """Personnage « jouet en blocs » : tête cubique arrondie, torse carré, bras et jambes en pavés."""
    root = J["root"]
    skin = spec.get("skin", SKINS[1])
    shirt = spec.get("shirt", "#1e88e5")
    pants = spec.get("pants", "#1f3f8f")
    shoes = spec.get("shoes", "#1b1b1f")
    hs = spec.get("head_scale", 1.0)
    hip_z = 0.5 if sit else 0.66
    hips = empty("hips", root, (0, 0, hip_z))
    J["hips"] = hips
    for side, sx in (("l", 1), ("r", -1)):
        hip = empty(side + "_hip", hips, (sx * 0.17, 0, 0))
        box((0.33, 0.36, 0.36), (0, 0, -0.17), pants, hip, bevel=0.06)
        knee = empty(side + "_knee", hip, (0, 0, -0.34))
        box((0.33, 0.36, 0.24), (0, 0, -0.1), skin if spec.get("shorts") else pants, knee, bevel=0.06)
        box((0.34, 0.4, 0.1), (0, -0.015, -0.27), shoes, knee, bevel=0.04)
        J[side + "_hip"], J[side + "_knee"] = hip, knee
        if sit:
            hip.rotation_euler[0], knee.rotation_euler[0] = -PI / 2, PI / 2
    box((0.7, 0.37, 0.14), (0, 0, 0.02), pants, hips, bevel=0.05)
    spine = empty("spine", hips, (0, 0, 0.06))
    J["spine"] = spine
    if spec.get("dress"):
        cyl(0.42, 0.5, (0, 0, -0.18), spec["dress"], hips, r2=0.36)
    box((0.72, 0.38, 0.62), (0, 0, 0.29), shirt, spine, bevel=0.1)
    if spec.get("number"):
        text(spec["number"], 0.3, (0, -0.193, 0.32), spec.get("number_color", "#1e7d32"), spine, extrude=0.01)
    if spec.get("chest_text"):
        text(spec["chest_text"], 0.08, (0, -0.193, 0.42), spec.get("number_color", "#111111"), spine)
    if spec.get("tie"):
        box((0.07, 0.02, 0.32), (0, -0.19, 0.36), spec["tie"], spine, bevel=0.01)
    if spec.get("collar"):
        for sx in (1, -1):
            prism(0.16, 0.03, 0.14, (sx * 0.08, -0.19, 0.5), spec["collar"], spine, rot=(PI, 0, sx * 0.4))
    sleeve = shirt if spec.get("sleeves", "long") == "long" else skin
    for side, sx in (("l", 1), ("r", -1)):
        sh = empty(side + "_sh", spine, (sx * 0.5, 0, 0.56))
        box((0.26, 0.32, 0.34), (0, 0, -0.12), shirt, sh, bevel=0.07)
        el = empty(side + "_el", sh, (0, 0, -0.29))
        box((0.25, 0.31, 0.22), (0, 0, -0.08), sleeve, el, bevel=0.06)
        box((0.25, 0.31, 0.14), (0, 0, -0.24), spec.get("hand_color", skin), el, bevel=0.06)
        hand = empty(side + "_hand", el, (0, -0.02, -0.3))
        J[side + "_sh"], J[side + "_el"], J[side + "_hand"] = sh, el, hand
    neck = empty("neck", spine, (0, 0, 0.6))
    cyl(0.13, 0.08, (0, 0, 0.02), skin, neck)
    head = empty("head", neck, (0, 0, 0.05))
    J["head"] = head
    cz = 0.25 * hs
    box((0.56 * hs, 0.5 * hs, 0.5 * hs), (0, 0, cz), skin, head, bevel=0.15 * hs)
    bloc_face(J, head, cz, hs, spec)
    bloc_hair(J, head, cz, hs, spec)
    bloc_extras(J, head, spine, cz, hs, spec)
    H = spec.get("height", 1.0)
    J["head_w"], J["body_w"] = 0.95 * hs, 1.0  # head_w sert au cadrage « close » (tête + épaules)
    J["face_local"] = cz
    J["face_z"] = (hip_z + 0.06 + 0.65 + cz) * H
    J["top"] = (hip_z + 0.06 + 0.65 + 0.5 * hs) * H


def recolor(J, fn):
    """Remplace la matière de chaque pièce du personnage par fn(couleur hexa)."""
    stack = [J["root"]]
    while stack:
        ob = stack.pop()
        stack.extend(ob.children)
        if ob.type in ("MESH", "FONT") and ob.data.materials:
            b = ob.data.materials[0].node_tree.nodes["Principled BSDF"]
            c = b.inputs["Base Color"].default_value
            ob.data.materials[0] = fn("#" + "".join(f"{int(min(1, v ** (1 / 2.2)) * 255):02x}" for v in c[:3]))


def make_glow(J, strength):
    """Rend tout le personnage lumineux (personnage magique, apparition, élu…)."""
    recolor(J, lambda c: mat(c, emit=strength))
    lamp("POINT", 80 * strength, (0, -0.6, 1.2), "#fff1c8", J["root"], size=0.8)


def make_ghost(J, alpha):
    """Personnage translucide (fantôme, invisible, souvenir)."""
    recolor(J, lambda c: mat(c, 0.3, alpha=alpha, emit=0.15))


# ================================================================ foule
DANCES = {"dance": "dance", "cheer": "cheer", "clap": "clap", "idle": None, "walk": "walk", "wave": "wave",
          "jump": "bounce", "talk": "talk", "disco": "disco"}


def crowd(shot):
    """Génère une foule de personnages en blocs aléatoires. Renvoie (cast, specs)."""
    c = shot["crowd"]
    rnd = random.Random(c.get("seed", 1))
    n = c.get("n", 20)
    x0, y0, x1, y1 = c.get("area", [-4, 1.5, 4, 8])
    do = c.get("do", "idle")
    cast, specs = [], {}
    pts = []
    tries = 0
    while len(pts) < n and tries < n * 60:
        tries += 1
        p = (rnd.uniform(x0, x1), rnd.uniform(y0, y1))
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 0.95 ** 2 for q in pts):
            pts.append(p)
    for k, (x, y) in enumerate(pts):
        cid = f"foule{k}"
        hair = rnd.choice(["flat", "flat", "flat", "bun", "long", "curly", "afro", "cap", "beanie", "none"])
        specs[cid] = {"kind": "bloc", "skin": rnd.choice(SKINS), "shirt": rnd.choice(SHIRTS),
                      "pants": rnd.choice(PANTS), "hair": hair, "hair_color": rnd.choice(HAIRS),
                      "hat_color": rnd.choice(SHIRTS), "blush": rnd.random() < 0.7,
                      "extras": ["antennae"] if rnd.random() < c.get("cafards", 0.0) else []}
        if specs[cid]["extras"]:
            specs[cid].update(skin="#6b3a1e", eyes="big", hair="flat", hair_color="#3a1d0e")
        face = c.get("face", 0) + rnd.uniform(-20, 20)
        acts = []
        act = DANCES.get(do, do)
        if act == "walk":
            dx, dy = c.get("dir", [0, -4])
            acts.append({"do": "walk", "dest": [x + dx, y + dy]})
            face = math.degrees(math.atan2(dx, -dy))
        elif act:
            off = rnd.uniform(0, 0.12)
            acts.append({"do": act, "from": off, "to": min(1.0, 1.0 - 0.1 + off)})
        cast.append({"id": cid, "at": [x, y], "face": face, "actions": acts, "scale": rnd.uniform(0.92, 1.06)})
    return cast, specs


# ================================================================ accessoires de la ville
@P("reveil", "réveil digital, chiffres rouges lumineux (text = heure, ex. 07:00) ; base au sol", 0.4, 0.1)
def _(g, p, c, t):
    block((0.34, 0.16, 0.16), (0, 0, 0), "#141414", g, bevel=0.03)
    box((0.29, 0.01, 0.11), (0, -0.081, 0.08), "#050505", g)
    text(t or "07:00", 0.085, (0, -0.088, 0.078), c or "#ff2020", g, emit=6.0)


@P("table_chevet", "table de chevet en bois ; base au sol", 0.8, 0.3)
def _(g, p, c, t):
    block((0.6, 0.5, 0.55), (0, 0, 0), c or "#8a5a35", g, bevel=0.03)
    box((0.5, 0.02, 0.16), (0, -0.25, 0.4), "#7a4e2d", g, bevel=0.01)
    sphere(0.025, (0, -0.27, 0.4), "#d9b46a", g)


@P("lampe_chevet", "petite lampe de chevet allumée ; base au sol", 0.6, 0.25)
def _(g, p, c, t):
    post(0.08, 0.04, (0, 0, 0), "#d9d2c3", g)
    post(0.02, 0.3, (0, 0, 0.04), "#d9d2c3", g)
    post(0.15, 0.2, (0, 0, 0.3), m=glow(c or "#f3e7c9", 1.2), parent=g, r2=0.11)
    lamp("POINT", 25, (0, 0, 0.38), "#ffe2b0", g, size=0.1)


@P("tapis", "tapis rond (color) ; posé au sol", 2.0, 0.0)
def _(g, p, c, t):
    cyl(1.0, 0.02, (0, 0, 0.01), c or "#f2c418", g, seg=48)


@P("fenetre", "fenêtre à volets verts (z = centre ; color = ciel derrière, ex. #1b2a55 la nuit)", 1.8, 0.0)
def _(g, p, c, t):
    box((1.3, 0.08, 1.5), (0, 0, 0), "#f4f4f0", g)
    box((1.12, 0.02, 1.32), (0, -0.045, 0), m=glow(c or "#a8d4f5", 0.8), parent=g)
    if (c or "").lower() in ("#1b2a55", "#0d1636", "#101a3a"):
        for k in range(6):
            box((0.08, 0.01, 0.06), (-0.4 + k * 0.16, -0.05, -0.45 + (k % 3) * 0.1), m=glow("#ffd36b", 3), parent=g)
    box((0.05, 0.03, 1.32), (0, -0.06, 0), "#f4f4f0", g)
    box((1.12, 0.03, 0.05), (0, -0.06, 0.1), "#f4f4f0", g)
    for sx in (1, -1):
        box((0.6, 0.05, 1.5), (sx * 0.98, -0.12, 0), p.get("shutter", "#2e9e4f"), g, rot=(0, 0, sx * 0.5), bevel=0.01)


@P("bonbonne", "bonbonne d'eau bleue avec étiquette goutte (à la main ou posée)", 0.5, 0)
def _(g, p, c, t):
    m = mat(c or "#3aa0f0", 0.08, alpha=0.75)
    cyl(0.13, 0.32, (0, 0, 0), m=m, parent=g)
    cyl(0.06, 0.08, (0, 0, 0.2), m=m, parent=g)
    cyl(0.04, 0.05, (0, 0, 0.26), "#1565c0", g)
    box((0.2, 0.02, 0.1), (0, -0.13, 0), "#ffffff", g)
    sphere(0.025, (0, -0.142, 0.0), "#1e88e5", g, scale=(0.8, 0.4, 1.1))


@P("lait", "bouteille de lait en verre, bouchon rouge (à la main)", 0.35, 0)
def _(g, p, c, t):
    cyl(0.06, 0.2, (0, 0, 0), "#fbfbf7", g)
    cyl(0.035, 0.06, (0, 0, 0.12), "#fbfbf7", g)
    cyl(0.037, 0.02, (0, 0, 0.16), c or "#d32f2f", g)
    if p.get("empty"):
        cyl(0.062, 0.2, (0, 0, 0), m=mat("#e8f3ff", 0.05, alpha=0.4), parent=g)


@P("verre_lait", "verre de lait (à la main)", 0.2, 0)
def _(g, p, c, t):
    cyl(0.045, 0.12, (0, 0, 0), m=mat("#e8f3ff", 0.05, alpha=0.35), parent=g)
    cyl(0.04, 0.09, (0, 0, -0.012), c or "#fbfbf7", g)


@P("doudou", "doudou ours en peluche (color)", 0.4, 0)
def _(g, p, c, t):
    col = c or "#b07a4a"
    sphere(0.1, (0, 0, -0.04), col, g, scale=(1, 0.85, 1.1))
    sphere(0.08, (0, 0, 0.12), col, g)
    for sx in (1, -1):
        sphere(0.03, (sx * 0.06, 0, 0.19), col, g)
        sphere(0.035, (sx * 0.1, -0.02, -0.02), col, g)
    sphere(0.03, (0, -0.07, 0.1), "#e8d2b0", g)
    for sx in (1, -1):
        sphere(0.01, (sx * 0.03, -0.075, 0.14), "#111111", g)


@P("pomme_rouge", "grosse pomme rouge brillante (à la main)", 0.2, 0)
def _(g, p, c, t):
    sphere(0.08, (0, 0, 0), m=mat(c or "#d81b1b", 0.25), parent=g)
    cyl(0.008, 0.04, (0, 0, 0.085), "#5d3a1a", g)


@P("arbre_rond", "arbre de boulevard taillé en boules (color)", 3.5, 1.8)
def _(g, p, c, t):
    col = c or "#3fbf45"
    post(0.12, 2.3, (0, 0, 0), "#6b4423", g)
    for (x, y, z, r) in ((0, 0, 3.0, 0.9), (0.55, 0.1, 2.6, 0.62), (-0.5, -0.1, 2.65, 0.6), (0.1, 0.45, 2.7, 0.6),
                         (0.05, -0.1, 3.7, 0.6)):
        sphere(r, (x, y, z), col, g, seg=20)
    cyl(0.5, 0.04, (0, 0, 0.02), "#4a4f57", g)


@P("lampadaire_paris", "lampadaire parisien noir à lanterne (allumé)", 4.0, 2.0)
def _(g, p, c, t):
    post(0.09, 0.5, (0, 0, 0), "#1e2428", g, r2=0.06)
    post(0.05, 3.4, (0, 0, 0.5), "#1e2428", g)
    post(0.16, 0.08, (0, 0, 3.85), "#1e2428", g)
    post(0.14, 0.42, (0, 0, 3.93), m=glow("#fff1c6", 6), parent=g, r2=0.18)
    post(0.21, 0.12, (0, 0, 4.35), "#1e2428", g, r2=0.02)


@P("potelet", "potelet / borne noire de trottoir", 1.0, 0.4)
def _(g, p, c, t):
    post(0.07, 0.8, (0, 0, 0), c or "#1e2428", g)
    sphere(0.075, (0, 0, 0.8), c or "#1e2428", g)
    cyl(0.075, 0.04, (0, 0, 0.65), "#c9a227", g)


def string_lights(g, p0, p1, sag=1.2, n=22, strength=6.0, seed=0):
    cols = ["#ff4d6d", "#ffd166", "#06d6a0", "#4cc9f0", "#f72585", "#ffffff", "#b5e48c", "#c77dff"]
    rnd = random.Random(seed)
    prev = None
    for k in range(n + 1):
        u = k / n
        pt = tuple(p0[i] + (p1[i] - p0[i]) * u for i in range(3))
        pt = (pt[0], pt[1], pt[2] - sag * 4 * u * (1 - u))
        if prev is not None:
            bar(prev, pt, 0.012, "#2a2a2a", g, seg=6)
        if 0 < k < n:
            sphere(0.09, (pt[0], pt[1], pt[2] - 0.09), m=glow(rnd.choice(cols), strength), parent=g, seg=12)
        prev = pt


@P("guirlande", "guirlande lumineuse multicolore tendue (largeur 8 m ; color ignoré)", 8.0, 0.0)
def _(g, p, c, t):
    string_lights(g, (-4, 0, 0), (4, 0, 0), sag=0.8, n=16)


@P("choc", "traits d'emphase blancs autour d'un objet (« ding ! »), face caméra", 0.8, 0.0)
def _(g, p, c, t):
    for sx in (1, -1):
        for k, a in enumerate((-0.45, 0.0, 0.45)):
            ang = a if sx > 0 else PI - a
            cx, cz = math.cos(ang) * 0.42, math.sin(ang) * 0.42
            box((0.16, 0.01, 0.025), (cx, 0, cz), m=glow(c or "#ffffff", 2.0), parent=g, rot=(0, -ang, 0))


@P("immeuble_paris", "immeuble haussmannien (façade vers −Y, 8 m de large ; lit = fenêtres allumées)", 20.0, 9.0)
def _(g, p, c, t):
    haussmann(g, 0, 0, 8.0, p.get("floors", 6), random.Random(p.get("seed", 0)), p.get("lit", False),
              c or "#efe6d2", shop=t or None)


@P("mairie", "hôtel de ville : dôme, horloge, drapeaux, MAIRIE (façade vers −Y, 34 m)", 34.0, 9.0)
def _(g, p, c, t):
    mairie(g, p.get("lit", False), t or "MAIRIE")


# ---------------------------------------------------------------- façades
def haussmann(g, x, y, w, floors, rnd, lit, color, shop=None):
    """Façade d'immeuble haussmannien orientée vers −Y, base centrée en (x, y)."""
    fh = 2.7
    H = 4.0 + floors * fh
    block((w, 3.0, H), (x, y + 1.5, 0), color, g)
    box((w + 0.2, 0.35, 0.25), (x, y - 0.1, 4.0), "#e2d6bd", g)
    box((w + 0.3, 0.45, 0.3), (x, y - 0.12, H), "#e2d6bd", g)
    prism(w, 3.2, 2.6, (x, y + 1.5, H), "#6d7b91", g)
    for k in range(3):
        block((0.7, 0.6, 0.9), (x - w / 3 + k * w / 3, y + 0.55, H + 0.3), "#7c8aa0", g)
        box((0.4, 0.02, 0.5), (x - w / 3 + k * w / 3, y + 0.24, H + 0.75), m=glow("#ffcf70", 2) if lit and
            rnd.random() < 0.5 else mat("#33405a"), parent=g)
    nwin = max(2, int(w / 2.6))
    for f in range(floors):
        z = 4.0 + f * fh + 0.5
        for k in range(nwin):
            wx = x - w / 2 + (k + 0.5) * w / nwin
            on = rnd.random() < (0.55 if lit else 0.18)
            box((1.0, 0.06, 1.75), (wx, y - 0.02, z + 0.88), m=glow("#ffc966", 2.5) if on else mat("#33435f", 0.2),
                parent=g)
            box((0.06, 0.08, 1.75), (wx, y - 0.04, z + 0.88), color, g)
            box((1.2, 0.12, 0.1), (wx, y - 0.06, z + 1.85), "#e2d6bd", g)
        if f in (1, floors - 1):
            box((w - 0.2, 0.5, 0.08), (x, y - 0.25, z), "#e2d6bd", g)
            box((w - 0.2, 0.04, 0.05), (x, y - 0.48, z + 0.75), "#1a1d22", g)
            for k in range(int(w / 0.5)):
                box((0.03, 0.03, 0.75), (x - w / 2 + 0.25 + k * 0.5, y - 0.48, z + 0.4), "#1a1d22", g)
    # rez-de-chaussée : vitrine ou porte
    if shop:
        box((w * 0.8, 0.08, 2.4), (x, y - 0.02, 1.35), m=glow("#ffe3a3", 0.6) if lit else mat("#3d4a5c", 0.15),
            parent=g)
        box((w * 0.86, 0.9, 0.12), (x, y - 0.45, 2.85), rnd.choice(["#c0392b", "#1e7d4f", "#1f4e8f", "#7b3f99"]), g,
            rot=(-0.35, 0, 0))
        box((w * 0.7, 0.06, 0.55), (x, y - 0.06, 3.45), "#1b2430", g)
        text(shop, 0.38, (x, y - 0.1, 3.45), "#f3d37a", g, emit=1.5 if lit else 0.3)
        if shop.upper().startswith("PHARMA"):
            for r in ((0, 0, 0), (0, PI / 2, 0)):
                box((0.7, 0.1, 0.22), (x + w / 2 - 0.5, y - 0.6, 3.5), m=glow("#22e07a", 4), parent=g, rot=r)
    else:
        block((1.6, 0.1, 2.9), (x, y - 0.02, 0), "#1f6b45", g, bevel=0.03)
        for sx in (1, -1):
            box((0.66, 0.02, 2.5), (x + sx * 0.38, y - 0.08, 1.5), "#24784e", g, bevel=0.02)
        for k in (-1, 1):
            box((w * 0.25, 0.05, 1.9), (x + k * w * 0.32, y - 0.02, 1.6), m=mat("#33435f", 0.2), parent=g)


def mairie(g, lit, label):
    cream, roofc = "#efe8d8", "#6d7b91"
    block((34, 8, 13), (0, 4, 0), cream, g)
    block((11, 9, 17), (0, 3.6, 0), "#f4eee0", g)
    prism(34, 8.4, 3.0, (0, 4, 13), roofc, g)
    sphere(3.2, (0, 4, 17), roofc, g, scale=(1, 1, 0.9))
    post(0.5, 1.6, (0, 4, 19.6), "#e8e2d2", g)
    post(0.2, 3.5, (0, 4, 21), "#9aa0a6", g)
    for k, col in enumerate(("#1e3a8a", "#ffffff", "#e53935")):
        box((0.6, 0.04, 1.0), (0.5 + k * 0.6, 4, 23.8), col, g)
    cyl(1.4, 0.15, (0, -0.95, 13.6), "#ffffff", g, rot=(PI / 2, 0, 0))
    torus(1.4, 0.08, (0, -1.0, 13.6), "#2b2b2b", g, rot=(PI / 2, 0, 0))
    box((0.1, 0.05, 1.0), (0, -1.06, 13.95), "#111111", g)
    box((0.7, 0.05, 0.1), (0.3, -1.06, 13.6), "#111111", g)
    box((10, 0.3, 1.0), (0, -0.98, 6.6), "#e2d6bd", g)
    text(label, 0.75, (0, -1.15, 6.6), "#b98a2e", g, emit=1.5 if lit else 0.0)
    for k in range(6):
        post(0.35, 5.8, (-4.5 + k * 1.8, -1.6, 0), "#f7f2e6", g)
    for sx in (1, -1):
        for f in range(3):
            for k in range(5):
                wx = sx * (7.5 + k * 2.0)
                on = lit and (k + f) % 2 == 0
                box((1.0, 0.06, 1.8), (wx, -0.02, 2.0 + f * 3.8), m=glow("#ffc966", 2.5) if on else
                    mat("#33435f", 0.2), parent=g)
        post(0.03, 3.0, (sx * 4.8, -0.9, 13.0), "#9aa0a6", g)
        for k, col in enumerate(("#1e3a8a", "#ffffff", "#e53935")):
            box((0.45, 0.03, 0.75), (sx * 4.8 + 0.08 + 0.225 + k * 0.45, -0.9, 15.5), col, g)
    for f in range(2):
        for k in range(3):
            box((1.1, 0.06, 2.0), (-2.6 + k * 2.6, -0.9, 8.2 + f * 3.0), m=glow("#ffc966", 2.5) if lit else
                mat("#33435f", 0.2), parent=g)
    box((2.6, 0.1, 3.4), (0, -0.92, 1.7), "#3a2a1e", g)


# ================================================================ décors
SHOPS = ["BOULANGERIE", "PHARMACIE", "CAFÉ", None, "FLEURS", None, "TABAC", None, "PRIMEUR", None]


def merge(before, name="decor"):
    """Fusionne en un seul objet les maillages fixes créés depuis `before` : Eevee rend tout noir
    au-delà de quelques milliers d'objets, et le boulevard en crée plus de 3000."""
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name not in before]
    for o in meshes:
        if o.modifiers:
            o.data = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
    with bpy.context.temp_override(active_object=meshes[0], selected_editable_objects=meshes, selected_objects=meshes):
        bpy.ops.object.join()
    meshes[0].name = name
    return meshes[0]


def boulevard(s, night):
    before = {o.name for o in bpy.context.scene.objects}
    g = empty("boulevard")
    rnd = random.Random(s.get("seed", 4))
    box((160, 160, 0.04), (0, 0, -0.02), m=tex("checker", "#aab4c6", "#b6c0d1", 60, rough=0.6))
    for side in (-1, 1):
        box((0.25, 120, 0.06), (side * 7.9, 20, 0.03), "#8f99aa")
        for k, y in enumerate(range(-24, 52, 8)):
            col = rnd.choice(["#efe6d2", "#f3ecdc", "#e9dfc9", "#f1e8d6"])
            fl = rnd.choice([5, 5, 6])
            bld = empty("imm", g, (side * 9.0, y + 4, 0), (0, 0, -side * PI / 2))
            haussmann(bld, 0, 0, 8.0, fl, rnd, night, col, shop=SHOPS[(k + (side > 0) * 3) % len(SHOPS)])
        for y in range(-18, 50, 6):
            put("arbre_rond", side * 6.4, y)
            put("lampadaire_paris", side * 6.4, y + 3)
            if night and -6 < y < 30:
                lamp("POINT", 260, (side * 6.4, y + 3, 4.0), "#ffd9a0", size=0.4)
        for y in [y * 1.6 for y in range(-12, 32)]:
            put("potelet", side * 7.5, y)
    for k, y in enumerate(range(-8, 50, 6)):
        string_lights(g, (-8.6, y, 11.5), (8.6, y + 2.5, 11.5), sag=1.6, n=24, strength=8 if night else 4, seed=k)
    m = empty("mairie", g, (0, 60, 0))
    mairie(m, night, s.get("mairie_text", "MAIRIE"))
    if s.get("coins", True):
        gold = mat("#f2c230", 0.3, 0.6, emit=0.3)
        for _ in range(26):
            cyl(0.13, 0.02, (rnd.uniform(-6, 6), rnd.uniform(-6, 40), 0.012), m=gold, parent=g)
    if night:
        lamp("AREA", 120, (0, -3, 9), "#9fb4ff", size=12, rot=(math.radians(35), 0, 0))
    merge(before)


@S("boulevard", "boulevard haussmannien piéton de jour : immeubles crème, commerces, arbres, lampadaires, "
                "guirlandes multicolores, mairie au fond (axe +Y, piétons entre x = −6 et 6)")
def _(s):
    boulevard(s, False)


@S("boulevard_nuit", "le même boulevard la nuit : fenêtres et guirlandes allumées, lampadaires", "night")
def _(s):
    boulevard(s, True)


@S("chambre", "chambre aux murs bleus : lit en bois couette rouge, chevet + lampe + réveil (clock = heure), "
              "tapis rond jaune, armoire, fenêtre à volets verts", indoor=True)
def _(s):
    night = s.get("sky") == "night"
    room(tex("bands_x", "#b07a4a", "#9e6c40", 3), mat(s.get("wall_color", "#2f5fc4" if night else "#8fc3e8")))
    put("bed", 0, 0.5, color=s.get("bed_color", "#d33a3a"))
    put("table_chevet", 1.45, 1.3)
    put("reveil", 1.55, 1.25, 0.55, text=s.get("clock", "07:00"))
    put("lampe_chevet", 1.3, 1.45, 0.55)
    put("tapis", 0.6, -1.6, color="#f2c418")
    put("wardrobe", -2.7, 1.3)
    put("fenetre", -0.6, 1.72, 2.3, color="#1b2a55" if night else "#a8d4f5")


# ================================================================ météo
def fcurves(ob):
    """Courbes d'animation d'un objet (Blender 4 : action.fcurves ; Blender 5 : couches / canaux)."""
    act = ob.animation_data.action
    if hasattr(act, "fcurves"):
        return list(act.fcurves)
    return [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


def rain(cfg, fps):
    """Pluie : traits clairs qui tombent en boucle autour de l'origine (x ±7, y −8…10)."""
    cfg = cfg if isinstance(cfg, dict) else {}
    before = {o.name for o in bpy.context.scene.objects}
    rnd = random.Random(9)
    m = mat("#d6e8ff", 0.2, alpha=0.5, emit=0.3)
    for _ in range(int(cfg.get("density", 700))):
        box((0.012, 0.012, 0.4), (rnd.uniform(-7, 7), rnd.uniform(-8, 10), rnd.uniform(0, 16)), m=m,
            rot=(0.08, 0, 0))
    ob = merge(before, "pluie")
    kf(ob, "location", 2, 1, 0.0)
    kf(ob, "location", 2, 1 + fps, -8.0)
    for fc in fcurves(ob):
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
        fc.modifiers.new("CYCLES")


def lightning(N, fps, at):
    """Éclairs : le soleil (ou la lune) s'allume brutalement deux fois de suite aux instants `at` (fractions)."""
    sun = bpy.data.objects.get("sun")
    if sun is None:
        return
    base = sun.data.energy
    times = at if isinstance(at, list) else [0.3, 0.75]
    sun.data.keyframe_insert("energy", frame=1)
    for t in times:
        f = 1 + int(t * (N - 1))
        for df, e in ((0, base), (1, base + 4), (3, base), (5, base + 2.5), (8, base)):
            sun.data.energy = e
            sun.data.keyframe_insert("energy", frame=f + df)
    sun.data.energy = base


# ================================================================ accessoires : village, port, légendes
FLAGS = ["#e53935", "#fdd835", "#43a047", "#1e88e5", "#8e24aa", "#fb8c00", "#ffffff"]


def bunting(g, p0, p1, sag=0.6, n=12, seed=0):
    rnd = random.Random(seed)
    prev = None
    for k in range(n + 1):
        u = k / n
        pt = tuple(p0[i] + (p1[i] - p0[i]) * u for i in range(3))
        pt = (pt[0], pt[1], pt[2] - sag * 4 * u * (1 - u))
        if prev is not None:
            bar(prev, pt, 0.01, "#3a3a3a", g, seg=6)
            mid = tuple((a + b) / 2 for a, b in zip(prev, pt))
            prism(0.38, 0.01, 0.45, (mid[0], mid[1], mid[2]), rnd.choice(FLAGS), g, rot=(PI, 0, 0))
        prev = pt


@P("fanions", "guirlande de fanions colorés tendue (largeur 8 m)", 8.0, 0.0)
def _(g, p, c, t):
    bunting(g, (-4, 0, 0), (4, 0, 0))


@P("pancarte", "pancarte en carton tenue à la main (text, color = encre)", 0.6, 0)
def _(g, p, c, t):
    box((0.5, 0.02, 0.36), (0, 0, 0), "#f5f1e6", g, bevel=0.01)
    lines = (t or "TEXTE").split("|")
    for k, line in enumerate(lines):
        text(line, 0.07, (0, -0.012, (len(lines) - 1) * 0.045 - k * 0.09), c or "#22306b", g)


@P("lanterne", "lanterne sur poteau en bois (allumée)", 2.5, 1.2)
def _(g, p, c, t):
    post(0.06, 2.0, (0, 0, 0), "#5d4030", g)
    block((0.22, 0.22, 0.3), (0, 0, 2.0), m=glow(c or "#ffcf70", 5), parent=g)
    block((0.28, 0.28, 0.06), (0, 0, 2.3), "#2b2b2b", g)


@P("maison_couleur", "maison de village colorée à toit pentu, volets (color = murs, lit = fenêtres allumées)", 7.0, 3.0)
def _(g, p, c, t):
    rnd = random.Random(p.get("seed", 1))
    wall = c or rnd.choice(["#e57373", "#64b5f6", "#ffd54f", "#81c784", "#f06292", "#4db6ac"])
    roof = p.get("roof", rnd.choice(["#c0392b", "#6d4c41", "#455a64", "#f4f1e6"]))
    block((5, 4, 4.2), (0, 2, 0), wall, g)
    prism(5.4, 4.6, 2.0, (0, 2, 4.2), roof, g)
    lit = p.get("lit", False)
    block((1.0, 0.1, 2.0), (0, -0.02, 0), p.get("door", "#5e35b1"), g, bevel=0.02)
    for x in (-1.6, 1.6):
        for z in (1.6, 3.3):
            box((0.85, 0.06, 0.9), (x, -0.03, z), "#f4f4f0", g)
            box((0.7, 0.07, 0.75), (x, -0.04, z), m=glow("#ffc966", 2.5) if lit else mat("#5f86a8", 0.2), parent=g)
            for sx in (1, -1):
                box((0.3, 0.06, 0.9), (x + sx * 0.62, -0.05, z), p.get("shutter", "#ffffff"), g)


@P("ecole", "école en brique rouge, portes bleues, bandeau ECOLE (text = autre nom)", 14.0, 4.0)
def _(g, p, c, t):
    brick = tex("bands_z", "#b5432f", "#a33a28", 30)
    block((12, 6, 7), (0, 3, 0), m=brick, parent=g)
    box((12.2, 0.4, 0.35), (0, -0.1, 7.0), "#f4f1e6", g)
    box((5, 0.12, 0.9), (0, -0.08, 5.9), c or "#1e63b8", g)
    text(t or "ECOLE", 0.7, (0, -0.16, 5.9), "#ffffff", g)
    for sx in (1, -1):
        block((1.2, 0.1, 2.4), (sx * 0.62, -0.03, 0), c or "#1e63b8", g, bevel=0.02)
    lit = p.get("lit", False)
    for x in (-4.6, -2.8, 2.8, 4.6):
        for z in (1.6, 4.2):
            box((1.3, 0.06, 1.4), (x, -0.03, z), "#f4f4f0", g)
            box((1.1, 0.07, 1.2), (x, -0.04, z), m=glow("#ffc966", 2.5) if lit else mat("#9cc7ec", 0.2), parent=g)
    box((4.2, 1.0, 0.12), (0, -0.5, 2.7), c or "#1e63b8", g)


@P("commerce", "commerce de village : façade crème, store rayé (color), enseigne (text = BOULANGERIE…)", 8.0, 2.5)
def _(g, p, c, t):
    block((6, 4, 5.5), (0, 2, 0), "#f1e4c8", g)
    box((6.2, 0.3, 0.3), (0, -0.05, 5.5), "#e2d0aa", g)
    box((4.6, 0.08, 2.2), (-0.4, -0.03, 1.3), m=glow("#ffe3a3", 0.8) if p.get("lit") else mat("#6f8faa", 0.15),
        parent=g)
    block((0.9, 0.1, 2.2), (2.4, -0.03, 0), "#6d4c41", g)
    for k in range(10):
        box((0.62, 1.1, 0.1), (-2.8 + k * 0.62, -0.55, 2.9), (c or "#c62828") if k % 2 == 0 else "#ffffff", g,
            rot=(-0.4, 0, 0))
    box((5, 0.08, 0.7), (0, -0.04, 3.85), "#5d3a1a", g)
    text(t or "BOULANGERIE", 0.42, (0, -0.1, 3.85), "#f6d58a", g)


@P("phare", "phare en pierre à bandes rouges, lanterne allumée (banners: true = bannières éclair)", 20.0, 8.0)
def _(g, p, c, t):
    stone = tex("noise", "#4b4f57", "#6a6e76", 6)
    post(2.0, 13, (0, 0, 0), m=stone, parent=g, r2=1.5)
    for z in (3.5, 7.5, 11.5):
        torus(1.95 - z * 0.035, 0.12, (0, 0, z), c or "#c0392b", g)
    cyl(2.1, 0.25, (0, 0, 13.1), "#3a3a3a", g)
    torus(2.0, 0.05, (0, 0, 14.0), "#222222", g)
    post(1.2, 2.0, (0, 0, 13.2), m=glow("#ffe08a", 5), parent=g)
    post(1.5, 1.4, (0, 0, 15.2), c or "#c0392b", g, r2=0.1)
    block((1.2, 0.3, 2.2), (0, -1.95, 0), "#3a2a1e", g)
    for z in (5.5, 9.5):
        box((0.6, 0.2, 0.9), (0, -1.8 + z * 0.03, z), m=glow("#ffc966", 2) if p.get("lit") else mat("#2b3440"),
            parent=g)
    if p.get("banners"):
        for sx in (1, -1):
            box((1.0, 0.05, 2.4), (sx * 1.1, -1.75, 9.5), "#1f2a6b", g)
            box((0.14, 0.03, 0.9), (sx * 1.1 + 0.08, -1.8, 9.75), "#fdd835", g, rot=(0, 0.45, 0))
            box((0.14, 0.03, 0.9), (sx * 1.1 - 0.08, -1.8, 9.25), "#fdd835", g, rot=(0, 0.45, 0))


@P("monstre_marin", "serpent de mer géant : anneaux qui sortent de l'eau (base = surface), tête à œil vert", 14.0, 3.0)
def _(g, p, c, t):
    col = c or "#1f5c63"
    for k, x in enumerate((-5, -1.5, 2.0)):
        torus(1.4 - k * 0.15, 0.55 - k * 0.05, (x, 0, 0), col, g, rot=(PI / 2, 0, 0), arc=0.5)
        for j in range(3):
            a = PI * (j + 1) / 4
            cyl(0.22, 0.6, (x + math.cos(a) * 1.4, 0, math.sin(a) * 2.0), "#123a3f", g, r2=0.0,
                rot=(0, -(a - PI / 2), 0))
    hx = 4.8
    bar((3.6, 0, 0), (hx, 0, 3.2), 0.55, col, g)
    sphere(1, (hx + 0.3, -0.2, 3.6), col, g, scale=(1.4, 1.0, 0.9))
    for sx in (1, -1):
        e = empty("oeil", g, (hx + 0.3 + sx * 0.6, -0.95, 3.85))
        sphere(0.3, (0, 0, 0), m=glow("#7dff4a", 3), parent=e, scale=(1, 0.4, 1))
        box((0.06, 0.05, 0.42), (0, -0.12, 0), "#050505", e)
    for k in range(4):
        cyl(0.18, 0.7, (hx - 0.2 + k * 0.25, 0.2, 4.4 - k * 0.1), "#123a3f", g, r2=0.0, rot=(0, -0.5, 0))


@P("oeil_geant", "œil de monstre en très gros plan : écailles, iris vert lumineux, pupille fendue", 3.0, 0.0)
def _(g, p, c, t):
    sphere(1, (0, 0.5, 0), m=tex("noise", "#163f45", "#2a6d74", 25), parent=g, scale=(1.6, 0.8, 1.2))
    sphere(0.75, (0, -0.15, 0), "#0b2226", g, scale=(1, 0.35, 0.8))
    sphere(0.6, (0, -0.3, 0), m=glow(c or "#7dff4a", 2.5), parent=g, scale=(1, 0.25, 1))
    box((0.12, 0.05, 0.95), (0, -0.46, 0), "#030303", g)
    sphere(0.06, (0.22, -0.48, 0.25), "#ffffff", g)


@P("bulles", "colonne de bulles qui montent (sous l'eau)", 2.0, 1.0)
def _(g, p, c, t):
    rnd = random.Random(3)
    m = mat("#cfefff", 0.05, alpha=0.4, emit=0.4)
    for _ in range(30):
        sphere(rnd.uniform(0.03, 0.1), (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 2.5)), m=m,
               parent=g, seg=12)


# ================================================================ décors : village, port
def village(s, night):
    before = {o.name for o in bpy.context.scene.objects}
    g = empty("village")
    box((160, 160, 0.04), (0, 0, -0.02), m=tex("checker", "#b4bac4", "#a6adb8", 70, rough=0.6))
    plan = [("ecole", {}), ("commerce", {"text": "BOULANGERIE", "color": "#c62828"}), ("maison_couleur", {"seed": 2}),
            ("maison_couleur", {"seed": 3}), ("commerce", {"text": "GLACES", "color": "#ec407a"}),
            ("maison_couleur", {"seed": 5}), ("commerce", {"text": "PHARMACIE", "color": "#2e7d32"}),
            ("maison_couleur", {"seed": 7})]
    for side in (-1, 1):
        y = -10
        for k in range(6):
            t, kw = plan[(k * 2 + (side > 0)) % len(plan)]
            w = {"ecole": 13, "commerce": 7, "maison_couleur": 6}[t]
            put(t, side * 9.0, y + w / 2, rot=-side * 90, lit=night, **kw)
            y += w + 0.5
        for y in range(-8, 40, 8):
            put("arbre_rond", side * 6.0, y, color="#58b947")
            put("lampadaire_paris", side * 6.0, y + 4)
            put("bench", side * 5.2, y + 2, rot=side * 90)
            if night and y < 24:
                lamp("POINT", 220, (side * 6.0, y + 4, 4.0), "#ffd9a0", size=0.4)
    m = empty("mairie", g, (0, 46, 0))
    m.scale = (0.55, 0.55, 0.55)
    mairie(m, night, s.get("mairie_text", "MAIRIE"))
    put("fountain", 0, 22)
    merge(before)


@S("village", "rue de petit village de jour : école en brique, boulangerie, glacier, pharmacie, maisons colorées, "
              "arbres, bancs, lampadaires, mairie au fond (allée piétonne x = −6…6)")
def _(s):
    village(s, s.get("sky") in ("night", "storm"))


@S("village_nuit", "le même village la nuit, fenêtres et lampadaires allumés", "night")
def _(s):
    village(s, True)


def port(s, night):
    before = {o.name for o in bpy.context.scene.objects}
    g = empty("port")
    rnd = random.Random(s.get("seed", 6))
    box((80, 14, 0.6), (0, -1, -0.3), m=tex("noise", "#a89a86", "#c2b49c", 9))
    box((300, 300, 0.04), (0, 150, -0.25), m=mat("#1f7fa8" if not night else "#0d3550", 0.05, alpha=0.92))
    box((400, 400, 0.04), (0, 150, -1.5), "#0b3a4f")
    for x in (-3.5, 4.0):
        block((2.2, 10, 0.2), (x, 10, -0.1), "#7a5535", g)
        for y in range(6, 16, 2):
            for sx in (1, -1):
                post(0.12, 1.6, (x + sx * 1.0, y, -1.3), "#5d4030", g)
    put("boat", 6.5, 9, -0.2, rot=20, color="#c62828")
    put("boat", -7, 12, -0.2, rot=-35, color="#1e88e5")
    for side in (-1, 1):
        for k, y in enumerate(range(-6, 8, 6)):
            put("maison_couleur", side * 11, y, rot=-side * 90, seed=rnd.randint(0, 99), lit=night)
        for y in (-5, 1, 6):
            put("palm", side * 7.5, y)
        for y in (-4, 2):
            put("lanterne", side * 6.0, y)
            if night:
                lamp("POINT", 150, (side * 6.0, y, 2.2), "#ffc070", size=0.3)
    for k, y in enumerate((-3, 3)):
        bunting(g, (-6.0, y + 2, 4.4), (6.0, y + 3, 4.4), sag=0.6, n=18, seed=k)
    sphere(1, (14, 40, -3), "#7a6a55", g, scale=(8, 6, 4))
    build_prop({"type": "phare", "lit": night, "banners": s.get("banners", False)}).location = (13, 38, 0.6)
    for x, sy in ((-40, 1.0), (-10, 1.3), (30, 1.1)):
        sphere(1, (x, 120, -5), "#3f6b4a", g, scale=(30 * sy, 14, 22 * sy))
    if night:
        lamp("POINT", 600, (13, 38, 14.5), "#ffe08a", size=1)
    merge(before)


@S("port", "village de pêcheurs sur une île : quai en pierre, mer, pontons, barques, maisons colorées, palmiers, "
           "lanternes, fanions, phare sur un rocher (la mer commence à y = 6)")
def _(s):
    port(s, s.get("sky") in ("night", "storm"))


@S("port_nuit", "le même port la nuit : lanternes, fenêtres et phare allumés", "night")
def _(s):
    port(s, True)
