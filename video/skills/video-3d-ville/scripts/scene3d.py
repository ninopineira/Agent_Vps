"""Rendu 3D des plans d'une story (à lancer DANS Blender, en arrière-plan) :

    blender -b --factory-startup -P scene3d.py -- --story story.json --timing voice/timing.json
            --out shots [--scale 100] [--samples 24] [--stills] [--only 0,3]
    blender -b --factory-startup -P scene3d.py -- --gallery sets|props|actions [--names a,b] --out galerie
    blender -b --factory-startup -P scene3d.py -- --catalog CATALOG.md

Chaque plan est reconstruit de zéro (décor, personnages, accessoires, caméra) puis rendu en JPEG :
shots/NN/0001.jpg… (ou stills/sNN.jpg avec --stills : une image vers 70 % de chaque plan).
Catalogues : v3d/sets.py (décors), v3d/props.py (accessoires), v3d/actions.py (actions),
v3d/ville.py (personnages en blocs, foule, boulevard, chambre, accessoires de la ville).
Un plan "split" rend deux caméras dans shots/NN/a et shots/NN/b (stills/sNNa.jpg, sNNb.jpg).
"""
import argparse
import json
import math
import random
import shutil
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from v3d import geo  # noqa: E402
from v3d.actions import ACTIONS, Ctx, arm  # noqa: E402
from v3d.geo import box, capsule, cyl, empty, kf, mat, shell, sphere, text, torus, wiggle  # noqa: E402
from v3d.props import PROPS, build_prop, dim  # noqa: E402
from v3d.sets import SETS, build_set  # noqa: E402
from v3d.ville import build_bloc, crowd, make_ghost, make_glow, rain, lightning  # noqa: E402  (enregistre aussi décors et accessoires de la ville)

SKILL = HERE.parent
FONT_FILE = SKILL / "assets" / "fonts" / "Montserrat-ExtraBold.ttf"
SKIN = "#f1c7a3"
SPLIT_W, SPLIT_H = 480, 1780  # taille d'un panneau d'écran partagé (assemble.py les pose sur un fond 1080x1920)


# ---------------------------------------------------------------- visage
def face(J, parent, cx, cz, rx, ry, rz, eye_r, spec, flat=False):
    """Yeux de dessin animé + sourcils + nez + bouche, posés sur l'avant (−Y) d'un volume."""
    def front_y(x, z):
        if flat:
            return -ry
        k = 1 - (x / rx) ** 2 - ((z - cz) / rz) ** 2
        return -ry * math.sqrt(max(k, 0.05))

    ez = cz + rz * 0.18
    J["eyes"], J["brows"] = [], []
    for sx in (1, -1):
        ex = sx * rx * 0.36
        e = empty("eye", parent, (ex, front_y(ex, ez) + eye_r * 0.35, ez))
        sphere(eye_r, (0, 0, 0), "#ffffff", e, scale=(1, 0.7, 1.15))
        sphere(eye_r * 0.45, (0, -eye_r * 0.62, -eye_r * 0.1), "#111111", e)
        J["eyes"].append(e)
        b = box((eye_r * 2.0, 0.012, eye_r * 0.38), (ex, front_y(ex, ez) - 0.01, ez + eye_r * 1.55),
                spec.get("brow_color", "#2a2420"), parent, bevel=0.004)
        J["brows"].append(b)
    J["brow_z"] = {b.name: b.location.z for b in J["brows"]}
    J["eye_r"] = eye_r
    if not flat and spec.get("nose", True):
        sphere(rx * 0.16, (0, front_y(0, cz) - rx * 0.04, cz - rz * 0.08), spec.get("nose_color", "#d9a383"), parent)
    mz = cz - rz * 0.42
    J["mouth"] = empty("mouth", parent, (0, front_y(0, mz) - 0.003, mz))
    sphere(1, (0, 0, 0), "#3a1a1c", J["mouth"], scale=(rx * 0.32, 0.012, rx * 0.075))


def build_arms(J, parent, shoulder_x, shoulder_z, spec, scale=1.0):
    skin = spec.get("arm_color", spec.get("skin", SKIN))
    shirt = spec.get("shirt")
    for side, sx in (("l", 1), ("r", -1)):
        sh = empty(side + "_sh", parent, (sx * shoulder_x, 0, shoulder_z), (0, -sx * 0.12, 0))
        capsule(0.058 * scale, 0.24 * scale, skin, sh)
        if shirt and spec.get("sleeves", "short") != "none":
            cyl(0.078 * scale, 0.16 * scale, (0, 0, -0.04 * scale), shirt, sh)
        el = empty(side + "_el", sh, (0, 0, -0.27 * scale), (-0.15, 0, 0))
        capsule(0.052 * scale, 0.22 * scale, shirt if spec.get("sleeves") == "long" and shirt else skin, el)
        hand = empty(side + "_hand", el, (0, 0, -0.30 * scale))
        sphere(0.066 * scale, (0, 0, 0), skin, hand, scale=(0.85, 0.75, 1.05))
        J[side + "_sh"], J[side + "_el"], J[side + "_hand"] = sh, el, hand


# ---------------------------------------------------------------- personnages
def build_human(J, spec, sit):
    root = J["root"]
    skin = spec.get("skin", SKIN)
    shirt = spec.get("shirt", "#cfd6dd")
    pants = spec.get("pants", "#2f5fa8")
    legs_c = skin if spec.get("shorts") else pants
    hs = spec.get("head_scale", 1.0)
    hip_z = 0.47 if sit else 0.88
    hips = empty("hips", root, (0, 0, hip_z))
    J["hips"] = hips
    for side, sx in (("l", 1), ("r", -1)):
        hip = empty(side + "_hip", hips, (sx * 0.11, 0, 0))
        capsule(0.082, 0.36, pants, hip)
        knee = empty(side + "_knee", hip, (0, 0, -0.42))
        capsule(0.07, 0.33, legs_c, knee)
        box((0.13, 0.24, 0.08), (0, -0.05, -0.42), spec.get("shoes", "#2f2f33"), knee, bevel=0.035)
        J[side + "_hip"], J[side + "_knee"] = hip, knee
        if sit:
            hip.rotation_euler[0], knee.rotation_euler[0] = -math.pi / 2, math.pi / 2
    box((0.44, 0.26, 0.18), (0, 0, 0.04), pants, hips, bevel=0.07)
    spine = empty("spine", hips, (0, 0, 0.06))
    J["spine"] = spine
    if spec.get("dress"):
        cyl(0.3, 0.55, (0, 0, -0.2), spec["dress"], hips, r2=0.22)
    box((0.46, 0.27, 0.6), (0, 0, 0.27), shirt, spine, bevel=0.11)
    if spec.get("tie"):
        box((0.06, 0.02, 0.3), (0, -0.14, 0.35), spec["tie"], spine, bevel=0.01)
    if spec.get("chest_text"):
        box((0.2, 0.02, 0.07), (0, -0.14, 0.3), "#c9a227", spine, bevel=0.01)
        text(spec["chest_text"], 0.045, (0, -0.152, 0.3), "#5a4300", spine)
    build_arms(J, spine, 0.29, 0.5, spec)
    neck = empty("neck", spine, (0, 0, 0.56))
    cyl(0.05, 0.1, (0, 0, 0.03), skin, neck)
    head = empty("head", neck, (0, 0, 0.05))
    J["head"] = head
    egg = spec.get("head") == "egg"
    rx, ry, rz = (0.14 * hs, 0.13 * hs, 0.16 * hs) if not egg else (0.19 * hs, 0.17 * hs, 0.26 * hs)
    cz = rz * 1.02
    sphere(1, (0, 0, cz), skin, head, scale=(rx, ry, rz))
    eye_r = rx * (0.24 if spec.get("eyes") == "big" or egg else 0.19)
    face(J, head, 0, cz, rx, ry, rz, eye_r, spec)
    hair = spec.get("hair", "short")
    hc = spec.get("hair_color", "#2b2420")
    R = 1.07
    if hair in ("short", "bun", "long", "afro"):
        shell(1, (0, 0.006, cz), hc, head, scale=(rx * R, ry * R, rz * R),
              keep=lambda co: co.z > 0.42 or (co.y > 0.15 and co.z > -0.35))
    if hair == "bun":
        sphere(rx * 0.52, (0, ry * 0.15, cz + rz * 1.12), hc, head)
        for sx in (1, -1):
            sphere(rx * 0.42, (sx * rx * 0.95, ry * 0.15, cz + rz * 0.25), hc, head)
    if hair == "long":
        box((rx * 2.1, 0.07, rz * 1.6), (0, ry * 0.85, cz - rz * 0.55), hc, head, bevel=0.03)
    if hair == "afro":
        sphere(1, (0, ry * 0.2, cz + rz * 0.35), hc, head, scale=(rx * 1.55, ry * 1.45, rz * 1.3))
    if hair == "mohawk":
        for k in range(5):
            cyl(0.03, 0.12, (0, -ry * 0.6 + k * ry * 0.35, cz + rz * 1.02), hc, head, r2=0.0, seg=8)
    if hair == "cap":
        shell(1, (0, 0, cz), spec.get("hat_color", "#c0392b"), head, scale=(rx * 1.08, ry * 1.08, rz * 1.08),
              keep=lambda co: co.z > 0.35)
        box((rx * 1.4, ry * 1.2, 0.02), (0, -ry * 1.05, cz + rz * 0.42), spec.get("hat_color", "#c0392b"), head, bevel=0.01)
    extras = spec.get("extras", [])
    if "glasses" in extras or "sunglasses" in extras:
        dark = "sunglasses" in extras
        for e in J["eyes"]:
            p = (e.location.x, e.location.y - eye_r * 0.75, e.location.z)
            torus(eye_r * 1.3, 0.0065, p, "#111111", head, rot=(math.pi / 2, 0, 0))
            if dark:
                cyl(eye_r * 1.3, 0.004, p, "#111111", head, rot=(math.pi / 2, 0, 0))
        box((rx * 0.2, 0.01, 0.01), (0, J["eyes"][0].location.y - eye_r * 0.75, J["eyes"][0].location.z), "#111111", head)
    if "beard" in extras:
        sphere(1, (0, -ry * 0.35, cz - rz * 0.55), spec.get("beard_color", hc), head, scale=(rx * 0.9, ry * 0.7, rz * 0.5))
        J["mouth"].location.y -= ry * 0.22
    if "mustache" in extras:
        box((rx * 0.6, 0.03, rz * 0.12), (0, J["mouth"].location.y - 0.01, J["mouth"].location.z + rz * 0.17),
            spec.get("beard_color", hc), head, bevel=0.012)
    if "chain" in extras:
        torus(0.16, 0.014, (0, -0.06, 0.5), "#d8a820", spine, rot=(0.75, 0, 0), m=mat("#e0b030", 0.25, 1.0))
    if "crown" in extras:
        build_prop({"type": "crown"}, head).location = (0, 0, cz + rz * 1.05)
    if "tophat" in extras:
        cyl(rx * 0.85, rz * 1.4, (0, 0, cz + rz * 1.5), "#111111", head)
        cyl(rx * 1.4, 0.015, (0, 0, cz + rz * 0.85), "#111111", head)
    if "helmet" in extras:
        shell(1, (0, 0, cz), spec.get("hat_color", "#fdd835"), head, scale=(rx * 1.15, ry * 1.15, rz * 1.12),
              keep=lambda co: co.z > 0.2)
    if "headphones" in extras:
        torus(rx * 1.08, 0.015, (0, 0, cz), "#222222", head, rot=(0, math.pi / 2, 0), arc=0.5)
        for sx in (1, -1):
            cyl(0.05, 0.04, (sx * rx * 1.05, 0, cz), "#222222", head, rot=(0, math.pi / 2, 0))
    J["head_w"], J["body_w"] = 2 * rx + 0.04, 0.75
    J["face_local"] = cz
    J["face_z"] = (hip_z + 0.67 + cz) * spec.get("height", 1.0)
    J["top"] = (hip_z + 0.67 + cz + rz) * spec.get("height", 1.0)


def build_object(J, spec):
    """Objet du quotidien vivant : boîte / œuf / cylindre avec un visage, des bras et des pattes."""
    root = J["root"]
    w, d, h = spec.get("size", [0.7, 0.28, 1.0])
    legs = spec.get("legs", "wires")
    leg_len = {"wires": 0.75, "stubs": 0.28, "none": 0.0}.get(legs, 0.0)
    if legs == "wires":
        for sx, c in ((0.18, "#7a4a24"), (-0.02, "#1d1d1d"), (-0.2, "#2155a3")):
            cyl(0.018, leg_len, (sx * w, 0, leg_len / 2), c, root)
    elif legs == "stubs":
        for side, sx in (("l", 0.25), ("r", -0.25)):
            hip = empty(side + "_hip", root, (sx * w, 0, leg_len))
            capsule(0.07, leg_len - 0.07, spec.get("arm_color", SKIN), hip)
            knee = empty(side + "_knee", hip, (0, 0, -leg_len + 0.04))
            box((0.13, 0.22, 0.08), (0, -0.04, 0.0), "#2f2f33", knee, bevel=0.035)
            J[side + "_hip"], J[side + "_knee"] = hip, knee
    body = empty("body", root, (0, 0, leg_len))
    J["head"] = J["hips"] = J["spine"] = body
    color = spec.get("color", "#e3e8e1")
    shape = spec.get("shape", "box")
    cz = h / 2
    if shape == "egg":
        sphere(1, (0, 0, cz), color, body, scale=(w / 2, d / 2, h / 2))
    elif shape == "cylinder":
        cyl(w / 2, h, (0, 0, cz), color, body)
    else:
        box((w, d, h), (0, 0, cz), color, body, bevel=min(w, d, h) * 0.18)
    flat = shape != "egg"
    fz = h * 0.62
    face(J, body, 0, fz, w / 2 * 0.9, d / 2, h * 0.22, w * 0.11, spec, flat=flat)
    if spec.get("display"):
        box((w * 0.72, 0.02, h * 0.16), (0, -d / 2 - 0.005, h * 0.32), "#bfe3b4", body, bevel=0.01)
        text(spec["display"], h * 0.07, (0, -d / 2 - 0.017, h * 0.32), "#1f3b1a", body)
    if spec.get("label"):
        text(spec["label"], h * 0.08, (0, -d / 2 - 0.012, h * 0.16), spec.get("label_color", "#222222"), body)
    if spec.get("stripe"):
        box((w * 0.9, 0.05, h * 0.05), (0, -d / 2, h * 0.12), spec["stripe"], body, bevel=0.012)
    if spec.get("arms", True):
        build_arms(J, body, w / 2 + 0.04, h * 0.55, spec, scale=spec.get("arm_scale", min(1.0, h * 1.2)))
    J["head_w"], J["body_w"] = w, w + (0.3 if spec.get("arms", True) else 0.05)
    J["face_local"] = fz
    J["face_z"] = leg_len + fz
    J["top"] = leg_len + h


def build_char(cid, spec, cast):
    x, y = cast.get("at", [0, 0])
    sit = cast.get("pose") == "sit"
    root = empty(cid, None, (x, y, cast.get("z", 0.0)), (0, 0, math.radians(cast.get("face", 0))))
    s = spec.get("height", 1.0) * cast.get("scale", 1.0)
    root.scale = (s, s, s)
    J = {"root": root, "spec": spec, "id": cid, "kind": spec.get("kind", "bloc"), "sit": sit, "s": s,
         "face0": root.rotation_euler.z, "at0": root.location.copy(), "speaking": cast.get("speaking", False)}
    if J["kind"] in ("human", "bloc"):
        (build_bloc if J["kind"] == "bloc" else build_human)(J, spec, sit)
        if sit and cast.get("seat", "stool") == "stool":
            cyl(0.24, 0.45, (0, 0.05, 0.225), "#b9bec4", root)
    else:
        build_object(J, spec)
    if spec.get("glow"):
        make_glow(J, 2.0 if spec["glow"] is True else spec["glow"])
    if spec.get("ghost"):
        make_ghost(J, 0.35 if spec["ghost"] is True else spec["ghost"])
    k = cast.get("scale", 1.0) * (1 if J["kind"] in ("human", "bloc") else spec.get("height", 1.0))
    J["face_z"] = J["face_z"] * k + cast.get("z", 0.0)
    J["top"] = J["top"] * k + cast.get("z", 0.0)
    return J


# ---------------------------------------------------------------- animation
def animate(J, cast, N, fps, words, lead, props_held):
    root = J["root"]
    ctx = Ctx(fps, N)
    acts = [a if isinstance(a, dict) else {"do": a} for a in cast.get("actions", [])]
    for side in ("l", "r"):
        if side in props_held and not any(
                a.get("side", "l" if a["do"] == "phone" else "r") == side and a["do"] in
                ("give", "point", "wave", "phone", "hold", "show", "call", "eat", "drink", "throw") for a in acts):
            acts.insert(0, {"do": "hold", "side": side})
    if J["sit"] and J["kind"] in ("human", "bloc"):
        for side in ("l", "r"):
            arm(J, side, 1, 2, fwd=0.55, out=0.1, elbow=0.9)
    if not cast.get("still") and not any(a["do"] == "still" for a in acts):
        wiggle(root, "rotation_euler", 2, 1, N, 0.025, 2.6, fps)
        if J["head"] is not root:
            wiggle(J["head"], "rotation_euler", 0, 1, N, 0.04, 1.9, fps)
    for a in acts:
        if a["do"] not in ACTIONS:
            raise SystemExit(f"action inconnue : {a['do']} (voir CATALOG.md)")
        f0 = 1 + int(a.get("from", 0.0) * (N - 1))
        f1 = max(1 + int(a.get("to", 1.0) * (N - 1)), f0 + 2)
        ACTIONS[a["do"]][0](J, a, f0, f1, ctx)
    if J["speaking"] and J.get("mouth"):
        m = J["mouth"]
        kf(m, "scale", 2, 1, geo.cur(m, "scale", 2))
        for _, ws, we in words:
            fs, fe = 1 + int((lead + ws) * fps), 1 + int((lead + we) * fps)
            if fe - fs < 2:
                continue
            base = geo.cur(m, "scale", 2)
            kf(m, "scale", 2, fs, base)
            kf(m, "scale", 2, (fs + fe) // 2, base + 1.8)
            kf(m, "scale", 2, fe, base)


def prop_anim(ob, p, N, fps):
    if "appear" in p:
        f0 = 1 + int(p["appear"] * (N - 1))
        s = ob.scale[0]
        for i in range(3):
            kf(ob, "scale", i, 1, 0.0)
            kf(ob, "scale", i, f0, 0.0)
            kf(ob, "scale", i, f0 + int(0.18 * fps), s * 1.15)
            kf(ob, "scale", i, f0 + int(0.3 * fps), s)
    if "vanish" in p:
        f0 = 1 + int(p["vanish"] * (N - 1))
        s = ob.scale[0]
        for i in range(3):
            kf(ob, "scale", i, f0, s)
            kf(ob, "scale", i, f0 + int(0.2 * fps), 0.0)
    if "to" in p:
        for i, v in enumerate(p["to"]):
            geo.move(ob, "location", i, 1 + int(p.get("move_from", 0.0) * (N - 1)),
                     1 + int(p.get("move_to", 1.0) * (N - 1)), v)
    if p.get("spin"):
        kf(ob, "rotation_euler", 2, 1, ob.rotation_euler.z)
        kf(ob, "rotation_euler", 2, N, ob.rotation_euler.z + p["spin"] * 2 * math.pi)
    if p.get("bob"):
        wiggle(ob, "location", 2, 1, N, p["bob"], 1.2, fps)


# ---------------------------------------------------------------- caméra
def camera(spec, chars, props, N, fps):
    cd = bpy.data.cameras.new("cam")
    cd.lens = spec.get("lens", 32)
    cd.clip_end = 500
    cam = bpy.data.objects.new("cam", cd)
    geo.COL.objects.link(cam)
    bpy.context.scene.camera = cam
    shot = spec.get("shot", "medium")
    tid = spec.get("target") or (next(iter(chars)) if chars else None)
    tgt = empty("target")
    if tid in chars:
        J = chars[tid]
        top, fz = J["top"], J["face_z"]
        # La cible suit la position du personnage, mais pas sa rotation ni son échelle (chute, salto, grow…).
        follow = tgt.constraints.new("COPY_LOCATION")
        follow.target, follow.use_offset = J["root"], True
        s = J["s"]  # échelle de départ (les actions la modifient ensuite)
        z = {"close": fz - 0.04 * top, "medium": fz - 0.24 * top, "wide": top * 0.5}.get(shot, fz)
        # Image verticale 9:16 : la largeur limite souvent plus que la hauteur.
        hw, bw = J["head_w"] * s, J["body_w"] * s
        H = {"close": max(0.5 * top, 0.9 * hw * 16 / 9), "medium": max(1.05 * top, 1.3 * bw * 16 / 9),
             "wide": max(1.6 * top, 2.2 * bw * 16 / 9)}.get(shot, 0.9 * top)
        at0 = J["at0"]
        tgt.location = (0, 0, z - at0.z)
        base = Vector((at0.x, at0.y, z))
        facing = J["face0"]  # orientation de départ (la marche la modifie ensuite)
    elif tid in props:
        ob, p = props[tid]
        ext, cz = dim(p)
        sc = p.get("scale", 1.0)
        size = sc * p.get("extent", ext)
        bpy.context.view_layer.update()
        base = ob.matrix_world.translation.copy() + Vector((0, 0, sc * p.get("center_z", cz)))
        tgt.location = base
        H = {"close": 1.3 * size, "medium": 2.2 * size, "wide": 4 * size}.get(shot, 2 * size)
        facing = 0.0
    else:
        base, H, facing = Vector((0, 0, 1.0)), 2.5, 0.0
        tgt.location = base
    H /= spec.get("zoom", 1.0)
    vfov = 2 * math.atan(18 / cd.lens)
    d = (H / 2) / math.tan(vfov / 2)
    ang = facing + math.radians(spec.get("angle", 0))
    hgt = spec.get("height", 0.0)
    move_kind = spec.get("move", "push")

    def pos(dist, a, h):
        return base + Vector((math.sin(a) * dist, -math.cos(a) * dist, h))

    if shot == "over" and spec.get("from") in chars:
        A = chars[spec["from"]]
        off = Vector((0.32, 0.75, 0))
        off.rotate(Matrix.Rotation(A["face0"], 3, "Z"))
        p0 = Vector((A["at0"].x, A["at0"].y, A["face_z"] + 0.12)) + off
        p1 = p0 + (base - p0) * 0.12
    else:
        k0, k1, a0, a1, h0, h1 = 1.07, 0.93, ang, ang, hgt, hgt
        if move_kind == "pull":
            k0, k1 = 0.9, 1.08
        elif move_kind == "static":
            k0 = k1 = 1.0
        elif move_kind == "pan":
            k0 = k1 = 1.0
            a0, a1 = ang - 0.2, ang + 0.2
        elif move_kind == "orbit":
            a0, a1 = ang - 0.5, ang + 0.5
        elif move_kind == "rise":
            h0, h1 = hgt - 0.3, hgt + 0.3
        elif move_kind == "punch":
            k0, k1 = 1.25, 0.95
        elif move_kind == "dolly_zoom":
            k0, k1 = 1.4, 0.75
        p0, p1 = pos(d * k0, a0, h0), pos(d * k1, a1, h1)
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    for i in range(3):
        kf(cam, "location", i, 1, p0[i])
    if move_kind == "punch":
        for i in range(3):
            kf(cam, "location", i, 1 + int(0.25 * fps), p1[i])
            kf(cam, "location", i, N, p1[i])
    else:
        for i in range(3):
            kf(cam, "location", i, N, p1[i])
    if spec.get("shake"):
        rnd = random.Random(7)
        amp = 0.012 * d * spec["shake"]
        for f in range(1, N + 1, 2):
            t = (f - 1) / max(N - 1, 1)
            for i in range(3):
                kf(cam, "location", i, f, p0[i] + (p1[i] - p0[i]) * t + rnd.uniform(-amp, amp))
    return cam


# ---------------------------------------------------------------- plan
RENDU = {"engine": "eevee", "threads": 0, "step": 1}  # --engine, --threads, --step


def moteur(sc, samples):
    """Eevee (carte graphique, ou émulée par le processeur) ou Cycles sur processeur (VPS sans carte)."""
    if RENDU["engine"] == "cycles":
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
    else:
        sc.render.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = samples
    if RENDU["threads"]:
        sc.render.threads_mode = "FIXED"
        sc.render.threads = RENDU["threads"]


def reset(scale, samples, N, fps):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    geo.init(FONT_FILE)
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = scale
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, N
    moteur(sc, samples)
    sc.eevee.shadow_pool_size = "1024"  # le village et la foule saturent le tampon d'ombres par défaut (512 Mo)
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    bloom(sc)
    return sc


def bloom(sc):
    """Halo lumineux autour des matières émissives (guirlandes, fenêtres, personnage qui brille)."""
    ng = bpy.data.node_groups.new("comp", "CompositorNodeTree")
    sc.compositing_node_group = ng
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl, gl, out = ng.nodes.new("CompositorNodeRLayers"), ng.nodes.new("CompositorNodeGlare"), ng.nodes.new("NodeGroupOutput")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Threshold"].default_value = 1.0
    gl.inputs["Strength"].default_value = 0.7
    gl.inputs["Size"].default_value = 0.6
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out.inputs[0])


def stage(shot, story, N, fps, words, lead):
    """Construit tout un plan (décor, personnages, accessoires, animation, caméra)."""
    build_set(shot.get("set", "field"), shot)
    if shot.get("rain"):
        rain(shot["rain"], fps)
    if shot.get("lightning"):
        lightning(N, fps, shot["lightning"])
    chars_spec = story.get("characters", {})
    chars, props, held = {}, {}, {}
    cast = list(shot.get("cast", []))
    if shot.get("crowd"):
        extra, specs = crowd(shot)
        cast += extra
        chars_spec = {**specs, **chars_spec}
    for c in cast:
        spec = dict(chars_spec.get(c["id"], {}))
        spec.update(c.get("override", {}))
        chars[c["id"]] = build_char(c["id"], spec, c)
    for k, p in enumerate(shot.get("props", [])):
        pid = p.get("id", f"p{k}")
        parent = None
        if p.get("hold"):
            who, side = (p["hold"].split(".") + ["r"])[:2]
            side = "l" if side.startswith("l") else "r"
            if who in chars and chars[who].get(side + "_hand"):
                parent = chars[who][side + "_hand"]
                held.setdefault(who, set()).add(side)
        ob = build_prop(p, parent)
        if parent:
            ob.location = p.get("offset", (0, -0.06, -0.04))
            ob.rotation_euler = [math.radians(v) for v in p.get("rot3", [0, 0, 0])]
        else:
            x, y = p.get("at", [0, 0])
            ob.location = (x, y, p.get("z", 0.0))
            r3 = p.get("rot3")
            ob.rotation_euler = [math.radians(v) for v in r3] if r3 else (0, 0, math.radians(p.get("rot", 0)))
        props[pid] = (ob, p)
        prop_anim(ob, p, N, fps)
    for c in cast:
        animate(chars[c["id"]], c, N, fps, words, lead, held.get(c["id"], set()))
    split = shot.get("split")
    cams = [camera(cs, chars, props, N, fps) for cs in (split or [shot.get("camera", {})])]
    bpy.context.scene.camera = cams[0]
    return cams


def render_shot(i, shot, story, tim, args, fps, lead):
    N = tim["frames"]
    sc = reset(args.scale, args.samples, N, fps)
    cams = stage(shot, story, N, fps, tim.get("words", []), lead)
    if len(cams) > 1:  # écran partagé : deux panneaux verticaux, assemblés par assemble.py
        sc.render.resolution_x, sc.render.resolution_y = SPLIT_W, SPLIT_H
    for k, cam in enumerate(cams):
        sc.camera = cam
        sub = "ab"[k] if len(cams) > 1 else ""
        if args.stills:
            sc.frame_set(max(1, int(N * 0.7)))
            sc.render.filepath = str(Path(args.out_stills) / f"s{i:02d}{sub}.jpg")
            bpy.ops.render.render(write_still=True)
        else:
            d = Path(args.out) / f"{i:02d}" / sub
            d.mkdir(parents=True, exist_ok=True)
            for old in d.glob("*.jpg"):
                old.unlink()
            sc.render.filepath = str(d) + "/"
            sc.frame_step = RENDU["step"]
            bpy.ops.render.render(animation=True)
            combler(d, N)
    print(f"[3d] plan {i:02d} : {N} images", flush=True)


def combler(d, N):
    """Avec --step > 1, Blender n'a rendu qu'une image sur `step` : chaque image sautée reçoit une copie
    de la précédente, pour que le montage trouve les N images (animation calée sur 30 i/s, saccade de jouet)."""
    prec = None
    for f in range(1, N + 1):
        img = Path(d) / f"{f:04d}.jpg"
        if img.exists():
            prec = img
        elif prec is not None:
            shutil.copyfile(prec, img)


# ---------------------------------------------------------------- galerie & catalogue
DUMMY = {"bob": {"kind": "bloc", "shirt": "#f4c20d", "pants": "#1f3f8f", "hair": "flat", "skin": "#c68c5c"},
         "obj": {"kind": "object", "size": [0.6, 0.35, 0.6], "color": "#cfd5dc", "legs": "stubs"}}


def gallery(kind, names, out, scale):
    out = Path(out) / kind
    out.mkdir(parents=True, exist_ok=True)
    fps = 30
    story = {"characters": DUMMY}
    table = {"sets": SETS, "props": PROPS, "actions": ACTIONS}[kind]
    for name in names or list(table):
        if kind == "sets":
            N, shot = 2, {"set": name, "cast": [{"id": "bob", "still": True}], "camera": {"shot": "wide", "target": "bob",
                                                                                          "zoom": 0.55, "move": "static"}}
            frame = 1
        elif kind == "props":
            ext, cz = PROPS[name][2], PROPS[name][3]
            p = {"type": name, "id": "x", "text": "TEXTE", "z": ext * 0.6 if cz == 0 else 0.0}
            N, shot = 2, {"set": "studio", "set_color": "#d9e3ea", "props": [p],
                          "camera": {"shot": "medium", "target": "x", "angle": 15, "height": 0.15, "move": "static"}}
            frame = 1
        else:
            N = 45
            shot = {"set": "studio", "set_color": "#d9e3ea",
                    "cast": [{"id": "bob", "at": [0, 0], "actions": [{"do": name, "dest": [0.8, -0.3], "side": "r"}]}],
                    "camera": {"shot": "wide", "target": "bob", "move": "static", "zoom": 0.8}}
            frame = int(N * 0.6)
        sc = reset(scale, 8, N, fps)
        stage(shot, story, N, fps, [], 0.15)
        sc.frame_set(frame)
        sc.render.filepath = str(out / f"{name}.jpg")
        bpy.ops.render.render(write_still=True)
        print(f"[galerie] {kind} {name}", flush=True)


def catalog(path):
    L = ["# Catalogue video-3d-ville", "",
         "Généré par `scene3d.py --catalog`. Noms à utiliser dans story.json.", ""]
    L += [f"## Décors ({len(SETS)}) — `\"set\"`", "", "| Nom | Description | Ciel |", "|---|---|---|"]
    L += [f"| `{k}` | {v[1]} | {v[2]} |" for k, v in SETS.items()]
    L += ["", "Ciels disponibles pour `\"sky\"` : day, sunset, night, space, overcast, underwater, indoor.", ""]
    L += [f"## Actions ({len(ACTIONS)}) — `\"actions\"`", "", "| Nom | Effet |", "|---|---|"]
    L += [f"| `{k}` | {v[1]} |" for k, v in ACTIONS.items()]
    L += ["", f"## Accessoires ({len(PROPS)}) — `\"props\": [{{\"type\": …}}]`", "", "| Nom | Description |", "|---|---|"]
    L += [f"| `{k}` | {v[1]} |" for k, v in PROPS.items()]
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"catalogue : {len(SETS)} décors, {len(ACTIONS)} actions, {len(PROPS)} accessoires -> {path}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--story")
    ap.add_argument("--timing")
    ap.add_argument("--out", default="shots")
    ap.add_argument("--out-stills", default="stills")
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--gallery", choices=["sets", "props", "actions"])
    ap.add_argument("--names", default="")
    ap.add_argument("--catalog")
    ap.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--step", type=int, default=1, help="une image rendue sur STEP, les autres recopiées")
    args = ap.parse_args(argv)
    RENDU.update(engine=args.engine, threads=max(args.threads, 0), step=max(args.step, 1))
    # Blender résout les chemins relatifs à sa façon (pas depuis le dossier courant) : tout en absolu.
    args.out, args.out_stills = str(Path(args.out).resolve()), str(Path(args.out_stills).resolve())
    if args.catalog:
        return catalog(Path(args.catalog).resolve())
    if args.gallery:
        return gallery(args.gallery, [n for n in args.names.split(",") if n], args.out, min(args.scale, 25))
    story = json.loads(Path(args.story).read_text(encoding="utf-8"))
    timing = json.loads(Path(args.timing).read_text(encoding="utf-8"))
    only = {int(x) for x in args.only.split(",") if x}
    Path(args.out_stills).mkdir(exist_ok=True)
    for i, shot in enumerate(story["shots"]):
        if only and i not in only:
            continue
        render_shot(i, shot, story, timing["shots"][i], args, timing["fps"], timing["lead"])


main()
