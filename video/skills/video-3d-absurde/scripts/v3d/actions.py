"""Catalogue d'actions. Chaque action reçoit le personnage J, ses paramètres `a` (dict) et sa plage [f0, f1].
Les poses sont tenues jusqu'à l'action suivante qui touche les mêmes articulations (utiliser "rest" pour revenir).
Articulations : root, hips (bassin, porte les jambes), spine (buste : torse, bras, tête), head, l_/r_sh (épaules),
l_/r_el (coudes), l_/r_hand, l_/r_hip, l_/r_knee, eyes, brows, mouth."""
import math

from .geo import PI, cur, kf, move, sphere, wiggle, mat

ACTIONS = {}  # nom -> (fonction, description)


def A(name, desc):
    def deco(fn):
        ACTIONS[name] = (fn, desc)
        return fn
    return deco


class Ctx:
    def __init__(self, fps, N):
        self.fps, self.N = fps, N

    def f(self, seconds):
        return max(1, int(seconds * self.fps))


# ---------------------------------------------------------------- outils de pose
def arm(J, side, f0, f1, fwd=0.0, out=0.12, elbow=0.15, twist=None):
    """fwd = bras levé vers l'avant (rad), out = écarté sur le côté, elbow = avant-bras plié vers l'avant."""
    sh, el = J.get(side + "_sh"), J.get(side + "_el")
    if not sh:
        return
    move(sh, "rotation_euler", 0, f0, f1, -fwd)
    move(sh, "rotation_euler", 1, f0, f1, -out if side == "l" else out)
    move(el, "rotation_euler", 0, f0, f1, -elbow)
    if twist is not None:
        move(sh, "rotation_euler", 2, f0, f1, twist if side == "l" else -twist)


def arms(J, f0, f1, **kw):
    for s in ("l", "r"):
        arm(J, s, f0, f1, **kw)


def leg(J, side, f0, f1, hip=0.0, knee=0.0, out=None):
    h, k = J.get(side + "_hip"), J.get(side + "_knee")
    if not h:
        return
    move(h, "rotation_euler", 0, f0, f1, -hip)
    move(k, "rotation_euler", 0, f0, f1, knee)
    if out is not None:
        move(h, "rotation_euler", 1, f0, f1, -out if side == "l" else out)


def rot(ob, f0, f1, x=None, y=None, z=None):
    for i, v in enumerate((x, y, z)):
        if v is not None:
            move(ob, "rotation_euler", i, f0, f1, v)


def loc(ob, f0, f1, x=None, y=None, z=None):
    for i, v in enumerate((x, y, z)):
        if v is not None:
            move(ob, "location", i, f0, f1, v)


def eyes(J, f0, f1, sx=1.0, sz=1.0):
    for e in J.get("eyes", []):
        move(e, "scale", 0, f0, f1, sx)
        move(e, "scale", 1, f0, f1, sx)
        move(e, "scale", 2, f0, f1, sz)


def mouth(J, f0, f1, open_=1.0, wide=1.0):
    m = J.get("mouth")
    if m:
        move(m, "scale", 2, f0, f1, open_)
        move(m, "scale", 0, f0, f1, wide)


def brows(J, f0, f1, tilt=0.0, dz=0.0):
    """tilt > 0 : sourcils froncés (en colère) ; < 0 : tristes / inquiets ; dz : hauteur."""
    for b, sgn in zip(J.get("brows", []), (1, -1)):
        move(b, "rotation_euler", 1, f0, f1, sgn * tilt)
        move(b, "location", 2, f0, f1, J["brow_z"][b.name] + dz)


def scale_all(J, f0, f1, sx, sy=None, sz=None):
    s = J["s"]
    for i, v in enumerate((sx, sy if sy is not None else sx, sz if sz is not None else sx)):
        move(J["root"], "scale", i, f0, f1, s * v)


def z0(J):
    return J["at0"].z


def walk_cycle(J, f0, f1, ctx, period=0.75, amp=0.5, arms_amp=0.35):
    if J.get("l_hip"):
        wiggle(J["l_hip"], "rotation_euler", 0, f0, f1, amp, period, ctx.fps, base=cur(J["l_hip"], "rotation_euler", 0))
        wiggle(J["r_hip"], "rotation_euler", 0, f0, f1, -amp, period, ctx.fps, base=cur(J["r_hip"], "rotation_euler", 0))
        wiggle(J["l_knee"], "rotation_euler", 0, f0, f1, amp * 0.7, period / 2, ctx.fps, base=amp * 0.7)
        wiggle(J["r_knee"], "rotation_euler", 0, f0, f1, amp * 0.7, period / 2, ctx.fps, base=amp * 0.7)
        kf(J["l_knee"], "rotation_euler", 0, f1, 0.0)
        kf(J["r_knee"], "rotation_euler", 0, f1, 0.0)
    else:
        wiggle(J["root"], "location", 2, f0, f1, 0.05, period / 2, ctx.fps)
    if J.get("l_sh") and arms_amp:
        wiggle(J["l_sh"], "rotation_euler", 0, f0, f1, -arms_amp, period, ctx.fps, base=0.0)
        wiggle(J["r_sh"], "rotation_euler", 0, f0, f1, arms_amp, period, ctx.fps, base=0.0)


def travel(J, a, f0, f1, ctx, backward=False):
    root = J["root"]
    x0, y0 = cur(root, "location", 0), cur(root, "location", 1)
    x1, y1 = a.get("dest", [x0 + 1.5, y0])
    heading = math.atan2(x1 - x0, -(y1 - y0)) + (PI if backward else 0)
    kf(root, "rotation_euler", 2, f0, heading)
    kf(root, "rotation_euler", 2, f1, heading)
    loc(root, f0, f1, x=x1, y=y1)


def hop(J, f0, f1, h):
    z = cur(J["root"], "location", 2)
    mid = (f0 + f1) // 2
    move(J["root"], "location", 2, f0, mid, z + h)
    move(J["root"], "location", 2, mid, f1, z)


# ================================================================ parole & gestes simples
@A("rest", "revient à la pose neutre (bras le long du corps, visage normal)")
def _(J, a, f0, f1, ctx):
    r = f0 + ctx.f(0.3)
    if J["sit"]:
        arms(J, f0, r, fwd=0.55, out=0.1, elbow=0.9)
    else:
        arms(J, f0, r, fwd=0.0, out=0.12, elbow=0.15, twist=0.0)
    rot(J["spine"], f0, r, 0, 0, 0)
    rot(J["head"], f0, r, 0, 0, 0)
    eyes(J, f0, r)
    mouth(J, f0, r)
    brows(J, f0, r)


@A("talk", "parle avec des gestes de la main droite (bouche synchronisée si speaking)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.35), f1)
    if J.get("r_sh"):
        arm(J, "r", f0, r, fwd=0.45, out=0.2, elbow=1.0)
        wiggle(J["r_el"], "rotation_euler", 0, r, f1, 0.3, 0.7, ctx.fps)
    if not J.get("speaking") and J.get("mouth"):
        wiggle(J["mouth"], "scale", 2, f0, f1, 1.2, 0.25, ctx.fps, base=1.6)


@A("explain", "explique avec les deux mains, paumes ouvertes")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.35), f1)
    arms(J, f0, r, fwd=0.6, out=0.35, elbow=0.9)
    for s, ph in (("l", 1), ("r", -1)):
        if J.get(s + "_el"):
            wiggle(J[s + "_el"], "rotation_euler", 0, r, f1, 0.25 * ph, 0.9, ctx.fps)


@A("whisper", "chuchote : se penche, main près de la bouche")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    rot(J["spine"], f0, r, x=-0.25, z=0.2)
    arm(J, a.get("side", "r"), f0, r, fwd=1.2, out=-0.3, elbow=2.0)


@A("shout", "crie : bouche grande ouverte, penché en avant, poings serrés")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    rot(J["spine"], f0, r, x=-0.2)
    mouth(J, f0, r, 3.6, 1.3)
    brows(J, f0, r, tilt=0.45)
    arms(J, f0, r, fwd=0.3, out=0.4, elbow=1.2)
    wiggle(J["root"], "location", 0, r, f1, 0.012, 0.1, ctx.fps, step=2)


@A("give", "tend un objet vers l'avant (side)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + ctx.f(0.35), f1), fwd=1.35, out=0.05, elbow=0.15)


@A("hold", "tient un objet devant soi (side) — automatique si un accessoire est tenu")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + 2, f1), fwd=0.75, out=0.15, elbow=1.25)


@A("show", "brandit un objet en l'air pour le montrer (side)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + ctx.f(0.3), f1), fwd=2.6, out=0.2, elbow=0.2)


@A("point", "pointe du doigt devant (side)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + ctx.f(0.3), f1), fwd=1.5, out=0.25, elbow=0.0)


@A("point_up", "pointe le ciel (side)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + ctx.f(0.3), f1), fwd=2.9, out=0.15, elbow=0.0)


@A("point_side", "montre quelque chose sur le côté (side)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + ctx.f(0.3), f1), fwd=0.2, out=1.5, elbow=0.0)


@A("wave", "fait coucou (side)")
def _(J, a, f0, f1, ctx):
    s = a.get("side", "r")
    r = min(f0 + ctx.f(0.3), f1)
    arm(J, s, f0, r, fwd=0.2, out=2.5, elbow=0.6)
    if J.get(s + "_el"):
        wiggle(J[s + "_el"], "rotation_euler", 1, r, f1, 0.45, 0.5, ctx.fps)


@A("phone", "regarde / téléphone avec un objet près du visage (side, l par défaut)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "l"), f0, min(f0 + ctx.f(0.35), f1), fwd=1.1, out=-0.15, elbow=1.65)


@A("call", "téléphone collé à l'oreille (side)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + ctx.f(0.35), f1), fwd=0.4, out=0.8, elbow=2.4)


@A("type", "tape sur un clavier (mains devant, doigts qui bougent)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    arms(J, f0, r, fwd=0.7, out=0.05, elbow=0.9)
    for s, ph in (("l", 1), ("r", -1)):
        if J.get(s + "_el"):
            wiggle(J[s + "_el"], "rotation_euler", 0, r, f1, 0.08 * ph, 0.18, ctx.fps, step=2)
    rot(J["head"], f0, r, x=0.15)


@A("eat", "mange : porte la main à la bouche plusieurs fois (side)")
def _(J, a, f0, f1, ctx):
    s = a.get("side", "r")
    r = min(f0 + ctx.f(0.3), f1)
    arm(J, s, f0, r, fwd=1.0, out=-0.2, elbow=2.1)
    if J.get(s + "_el"):
        wiggle(J[s + "_el"], "rotation_euler", 0, r, f1, 0.35, 0.6, ctx.fps)
    if J.get("mouth"):
        wiggle(J["mouth"], "scale", 2, r, f1, 1.0, 0.3, ctx.fps, base=1.8)


@A("drink", "boit : bras levé, tête en arrière (side)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    arm(J, a.get("side", "r"), f0, r, fwd=1.5, out=-0.2, elbow=1.9)
    rot(J["head"], f0, r, x=-0.35)


@A("throw", "lance un objet (side) : armé puis lancer")
def _(J, a, f0, f1, ctx):
    s = a.get("side", "r")
    mid = f0 + (f1 - f0) // 2
    arm(J, s, f0, mid, fwd=2.6, out=0.3, elbow=1.5)
    arm(J, s, mid, mid + ctx.f(0.15), fwd=1.3, out=0.1, elbow=0.0)
    rot(J["spine"], f0, mid, z=0.3 if s == "r" else -0.3)
    rot(J["spine"], mid, mid + ctx.f(0.15), z=-0.2 if s == "r" else 0.2)


@A("push", "pousse avec les deux mains")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    arms(J, f0, r, fwd=1.45, out=0.1, elbow=0.2)
    rot(J["spine"], f0, r, x=-0.3)


@A("pull", "tire quelque chose vers soi")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    arms(J, f0, r, fwd=1.3, out=0.05, elbow=0.4)
    rot(J["spine"], f0, r, x=0.25)
    wiggle(J["spine"], "rotation_euler", 0, r, f1, 0.1, 0.5, ctx.fps, base=0.25)


@A("punch", "coup de poing cartoon répété (side)")
def _(J, a, f0, f1, ctx):
    s = a.get("side", "r")
    arm(J, s, f0, f0 + 3, fwd=1.4, out=0.0, elbow=1.6)
    if J.get(s + "_el"):
        wiggle(J[s + "_el"], "rotation_euler", 0, f0 + 3, f1, 0.8, 0.35, ctx.fps, base=-0.8)


@A("kick", "coup de pied (side)")
def _(J, a, f0, f1, ctx):
    s = a.get("side", "r")
    mid = (f0 + f1) // 2
    leg(J, s, f0, f0 + ctx.f(0.2), hip=-0.4, knee=0.8)
    leg(J, s, f0 + ctx.f(0.2), f0 + ctx.f(0.35), hip=1.3, knee=0.0)
    leg(J, s, mid, f1, hip=0.0, knee=0.0)
    arms(J, f0, f0 + ctx.f(0.2), fwd=0.3, out=0.9, elbow=0.4)


@A("hug", "fait un câlin (bras en cercle devant)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    arms(J, f0, r, fwd=1.3, out=-0.35, elbow=0.9)


@A("salute", "salut militaire (side)")
def _(J, a, f0, f1, ctx):
    arm(J, a.get("side", "r"), f0, min(f0 + ctx.f(0.3), f1), fwd=0.6, out=1.3, elbow=2.3)
    rot(J["spine"], f0, f0 + ctx.f(0.3), x=0.08)


@A("thumbs_up", "pouce levé, content (side)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    arm(J, a.get("side", "r"), f0, r, fwd=1.0, out=0.3, elbow=1.4)
    mouth(J, f0, r, 1.6, 1.3)


# ================================================================ émotions
@A("shock", "choc : bras en l'air, yeux exorbités, bouche ouverte, petit saut")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.35), f1)
    arms(J, f0, r, fwd=0.35, out=2.3, elbow=0.4)
    eyes(J, f0, r, 1.35, 1.35)
    mouth(J, f0, r, 3.2, 0.8)
    brows(J, f0, r, dz=0.02)
    hop(J, f0, f0 + ctx.f(0.32), 0.12)


@A("arms_up", "lève les deux bras")
def _(J, a, f0, f1, ctx):
    arms(J, f0, min(f0 + ctx.f(0.3), f1), fwd=0.35, out=2.3, elbow=0.4)


@A("surprise", "surpris : recule la tête, yeux grands, sourcils hauts")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.2), f1)
    eyes(J, f0, r, 1.3, 1.4)
    brows(J, f0, r, tilt=-0.15, dz=0.025)
    mouth(J, f0, r, 2.4, 0.7)
    rot(J["head"], f0, r, x=-0.15)
    rot(J["spine"], f0, r, x=0.12)


@A("scared", "a peur : tremble, mains devant, sourcils inquiets")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    arms(J, f0, r, fwd=1.2, out=0.3, elbow=1.6)
    brows(J, f0, r, tilt=-0.35, dz=0.015)
    eyes(J, f0, r, 1.2, 1.3)
    mouth(J, f0, r, 1.8, 1.2)
    rot(J["spine"], f0, r, x=0.15)
    wiggle(J["root"], "location", 0, r, f1, 0.012, 0.08, ctx.fps, step=2)


@A("angry", "en colère : sourcils froncés, tremble")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    brows(J, f0, r, tilt=0.45)
    wiggle(J["root"], "location", 0, f0, f1, 0.015, 0.12, ctx.fps, step=2)


@A("rage", "fureur : poings serrés qui tremblent, crie")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    arms(J, f0, r, fwd=0.6, out=0.5, elbow=1.8)
    brows(J, f0, r, tilt=0.55)
    mouth(J, f0, r, 2.8, 1.4)
    wiggle(J["root"], "location", 0, r, f1, 0.025, 0.08, ctx.fps, step=2)
    hop(J, r, r + ctx.f(0.25), 0.08)


@A("sad", "triste : tête basse, épaules tombantes, sourcils tristes")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.5), f1)
    rot(J["head"], f0, r, x=0.35)
    rot(J["spine"], f0, r, x=-0.12)
    brows(J, f0, r, tilt=-0.4)
    mouth(J, f0, r, 0.8, 0.7)
    arms(J, f0, r, fwd=0.05, out=0.05, elbow=0.05)


@A("cry", "pleure : larmes qui coulent, tête basse")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    rot(J["head"], f0, r, x=0.2)
    brows(J, f0, r, tilt=-0.45)
    mouth(J, f0, r, 2.0, 1.2)
    wiggle(J["spine"], "location", 2, r, f1, 0.015, 0.35, ctx.fps)
    m = mat("#6ec6ff", 0.05)
    for e in J.get("eyes", []):
        er = J.get("eye_r", 0.03)
        for k in range(3):
            d = sphere(er * 0.45, (0, -er * 0.6, -er), parent=e, m=m, scale=(1, 1, 1.4))
            t0 = r + k * ctx.f(0.35)
            if t0 >= f1:
                continue
            for i in range(3):
                kf(d, "scale", i, 1, 0.0)
                kf(d, "scale", i, t0, 0.0)
                kf(d, "scale", i, t0 + 2, 1.0)
            kf(d, "location", 2, t0, -er)
            kf(d, "location", 2, min(t0 + ctx.f(0.8), f1), -er * 6)


@A("laugh", "rit aux éclats : secoue le buste, bouche ouverte, yeux plissés")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.2), f1)
    eyes(J, f0, r, 1.0, 0.35)
    mouth(J, f0, r, 3.0, 1.3)
    rot(J["head"], f0, r, x=-0.2)
    wiggle(J["spine"], "rotation_euler", 0, r, f1, 0.12, 0.25, ctx.fps, base=0.05)
    if J.get("mouth"):
        wiggle(J["mouth"], "scale", 2, r, f1, 0.8, 0.25, ctx.fps, base=2.6)


@A("smile", "sourit, content")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    mouth(J, f0, r, 1.6, 1.4)
    eyes(J, f0, r, 1.0, 0.85)
    brows(J, f0, r, dz=0.01)


@A("love", "amoureux : yeux qui battent, mains jointes sur le cœur, se dandine")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    arms(J, f0, r, fwd=0.9, out=-0.45, elbow=1.6)
    eyes(J, f0, r, 1.2, 1.2)
    wiggle(J["root"], "rotation_euler", 1, r, f1, 0.1, 0.8, ctx.fps, base=0.0)
    for e in J.get("eyes", []):
        wiggle(e, "scale", 2, r, f1, 0.25, 0.5, ctx.fps, base=1.15)


@A("disgust", "dégoûté : recule, grimace, main levée")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    rot(J["spine"], f0, r, x=0.25, z=0.2)
    rot(J["head"], f0, r, z=-0.4)
    brows(J, f0, r, tilt=0.3)
    mouth(J, f0, r, 0.6, 1.4)
    arm(J, "r", f0, r, fwd=1.2, out=0.4, elbow=1.3)


@A("proud", "fier : torse bombé, poings sur les hanches, menton levé")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    arms(J, f0, r, fwd=-0.3, out=0.9, elbow=1.9)
    rot(J["spine"], f0, r, x=0.12)
    rot(J["head"], f0, r, x=-0.2)
    mouth(J, f0, r, 1.0, 1.3)


@A("bored", "s'ennuie : soupire, tête sur le côté, paupières lourdes")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.5), f1)
    eyes(J, f0, r, 1.0, 0.5)
    rot(J["head"], f0, r, y=0.25)
    arms(J, f0, r, fwd=0.0, out=0.05, elbow=0.0)
    mouth(J, f0, r, 0.7, 0.8)


@A("confused", "perplexe : se gratte la tête, sourcil levé")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.35), f1)
    arm(J, "r", f0, r, fwd=1.1, out=1.0, elbow=2.4)
    wiggle(J["r_el"], "rotation_euler", 0, r, f1, 0.15, 0.3, ctx.fps) if J.get("r_el") else None
    rot(J["head"], f0, r, y=-0.2)
    for b, dz in zip(J.get("brows", []), (0.025, -0.005)):
        move(b, "location", 2, f0, r, J["brow_z"][b.name] + dz)


@A("think", "réfléchit : main au menton, regard en l'air")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    arm(J, "r", f0, r, fwd=0.9, out=-0.25, elbow=2.3)
    arm(J, "l", f0, r, fwd=0.6, out=-0.3, elbow=1.6)
    rot(J["head"], f0, r, x=-0.2, z=0.2)


@A("idea", "a une idée : doigt levé, petit saut, yeux grands")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    arm(J, "r", f0, r, fwd=2.4, out=0.2, elbow=0.6)
    eyes(J, f0, r, 1.3, 1.3)
    brows(J, f0, r, dz=0.02)
    hop(J, f0, f0 + ctx.f(0.3), 0.1)


@A("facepalm", "facepalm : main sur le visage, tête baissée")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.35), f1)
    arm(J, "r", f0, r, fwd=1.3, out=-0.2, elbow=2.2)
    rot(J["head"], f0, r, x=0.3)


@A("hide_face", "se cache le visage dans les mains")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.35), f1)
    arms(J, f0, r, fwd=1.4, out=-0.25, elbow=2.1)
    rot(J["head"], f0, r, x=0.25)
    rot(J["spine"], f0, r, x=-0.15)


@A("shrug", "hausse les épaules, mains ouvertes")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    arms(J, f0, r, fwd=0.3, out=0.7, elbow=1.4)
    rot(J["head"], f0, r, y=0.2)
    brows(J, f0, r, tilt=-0.2, dz=0.015)
    loc(J["spine"], f0, r, z=cur(J["spine"], "location", 2) + 0.03)


@A("sleep", "dort : yeux fermés, tête penchée, respire lentement")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.5), f1)
    eyes(J, f0, r, 1.0, 0.08)
    rot(J["head"], f0, r, x=0.35, y=0.3)
    mouth(J, f0, r, 1.4, 0.6)
    wiggle(J["spine"], "rotation_euler", 0, r, f1, 0.05, 1.8, ctx.fps, base=0.0)


@A("yawn", "bâille, bras qui s'étirent")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.5), f1)
    arms(J, f0, r, fwd=0.2, out=2.7, elbow=0.6)
    mouth(J, f0, r, 3.6, 0.9)
    eyes(J, f0, r, 1.0, 0.2)
    rot(J["head"], f0, r, x=-0.25)


@A("stretch", "s'étire, bras au ciel, sur la pointe des pieds")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.5), f1)
    arms(J, f0, r, fwd=2.9, out=0.2, elbow=0.0)
    loc(J["root"], f0, r, z=z0(J) + 0.05)
    eyes(J, f0, r, 1.0, 0.3)


@A("wink", "fait un clin d'œil, sourire en coin")
def _(J, a, f0, f1, ctx):
    e = J.get("eyes", [])
    if e:
        mid = f0 + ctx.f(0.15)
        move(e[0], "scale", 2, f0, mid, 0.08)
        move(e[0], "scale", 2, mid + ctx.f(0.35), mid + ctx.f(0.45), 1.0)
    mouth(J, f0, f0 + ctx.f(0.2), 1.2, 1.3)
    rot(J["head"], f0, f0 + ctx.f(0.2), y=0.15)


@A("blink", "cligne des yeux plusieurs fois")
def _(J, a, f0, f1, ctx):
    f = f0
    while f + 6 < f1:
        for e in J.get("eyes", []):
            kf(e, "scale", 2, f, cur(e, "scale", 2) or 1.0)
            kf(e, "scale", 2, f + 2, 0.08)
            kf(e, "scale", 2, f + 4, 1.0)
        f += ctx.f(0.7)


@A("sweat", "transpire, stressé (goutte bleue sur le front)")
def _(J, a, f0, f1, ctx):
    head = J["head"]
    d = sphere(0.025, (J["head_w"] * 0.35, -0.05, J["face_local"] + 0.12), parent=head, m=mat("#6ec6ff", 0.05),
               scale=(1, 1, 1.5))
    for i in range(3):
        kf(d, "scale", i, 1, 0.0)
        kf(d, "scale", i, f0, 0.0)
        kf(d, "scale", i, f0 + ctx.f(0.2), 1.0)
    kf(d, "location", 2, f0 + ctx.f(0.2), d.location.z)
    kf(d, "location", 2, f1, d.location.z - 0.12)
    brows(J, f0, f0 + ctx.f(0.2), tilt=-0.3)


# ================================================================ tête & regard
@A("nod", "acquiesce (oui de la tête)")
def _(J, a, f0, f1, ctx):
    wiggle(J["head"], "rotation_euler", 0, f0, f1, 0.18, 0.5, ctx.fps, base=0.0)


@A("refuse", "secoue la tête (non), sourcils froncés")
def _(J, a, f0, f1, ctx):
    wiggle(J["head"], "rotation_euler", 2, f0, f1, 0.35, 0.45, ctx.fps, base=0.0)
    brows(J, f0, min(f0 + ctx.f(0.3), f1), tilt=0.35)


@A("look", "tourne la tête : dir = left / right / up / down / camera")
def _(J, a, f0, f1, ctx):
    d = a.get("dir", "left")
    r = min(f0 + ctx.f(0.3), f1)
    v = {"left": (0, 0, 0.6), "right": (0, 0, -0.6), "up": (-0.4, 0, 0), "down": (0.4, 0, 0), "camera": (0, 0, 0)}[d]
    rot(J["head"], f0, r, *v)


@A("look_around", "regarde à gauche puis à droite, méfiant")
def _(J, a, f0, f1, ctx):
    q = (f1 - f0) // 4
    rot(J["head"], f0, f0 + q, z=0.6)
    rot(J["head"], f0 + q * 2, f0 + q * 3, z=-0.6)
    rot(J["head"], f0 + q * 3 + 2, f1, z=0.0)
    brows(J, f0, f0 + q, tilt=0.25)


@A("headbang", "headbang (tête qui bat la mesure)")
def _(J, a, f0, f1, ctx):
    wiggle(J["head"], "rotation_euler", 0, f0, f1, 0.4, 0.35, ctx.fps, base=0.1)
    wiggle(J["spine"], "rotation_euler", 0, f0, f1, 0.12, 0.35, ctx.fps, base=0.0)


# ================================================================ corps entier
@A("bow", "révérence / s'incline")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    rot(J["spine"], f0, r, x=-0.9)
    rot(J["spine"], f1 - ctx.f(0.3), f1, x=0.0)


@A("lean", "s'appuie / se penche sur le côté (dir = left / right)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    rot(J["spine"], f0, r, y=0.3 if a.get("dir", "left") == "left" else -0.3)


@A("kneel", "se met à genoux")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    for s in ("l", "r"):
        leg(J, s, f0, r, hip=0.0, knee=1.55)
    loc(J["root"], f0, r, z=z0(J) - 0.4)


@A("pray", "supplie / prie : à genoux, mains jointes")
def _(J, a, f0, f1, ctx):
    ACTIONS["kneel"][0](J, a, f0, f1, ctx)
    r = min(f0 + ctx.f(0.4), f1)
    arms(J, f0, r, fwd=1.2, out=-0.45, elbow=1.2)
    rot(J["head"], f0, r, x=-0.25)
    brows(J, f0, r, tilt=-0.35)


@A("sit_down", "s'assoit (sur ce qu'il y a derrière lui)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.5), f1)
    for s in ("l", "r"):
        leg(J, s, f0, r, hip=PI / 2, knee=PI / 2)
    loc(J["root"], f0, r, z=z0(J) - 0.41)
    arms(J, f0, r, fwd=0.55, out=0.1, elbow=0.9)


@A("stand_up", "se lève (depuis assis)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.5), f1)
    for s in ("l", "r"):
        leg(J, s, f0, r, hip=0.0, knee=0.0)
    loc(J["root"], f0, r, z=z0(J) + (0.41 if J["sit"] else 0.0))
    arms(J, f0, r, fwd=0.0, out=0.12, elbow=0.15)


@A("fall", "tombe à la renverse (à plat dos)")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    move(J["root"], "rotation_euler", 0, f0, r, -PI / 2 + 0.05)
    loc(J["root"], f0, r, z=z0(J) + 0.13)
    arms(J, f0, r, fwd=0.4, out=1.6, elbow=0.3)
    eyes(J, f0, r, 1.0, 0.3)


@A("faint", "s'évanouit : vacille puis tombe en arrière")
def _(J, a, f0, f1, ctx):
    w = f0 + ctx.f(0.6)
    wiggle(J["root"], "rotation_euler", 1, f0, w, 0.15, 0.4, ctx.fps, base=0.0)
    eyes(J, f0, w, 1.0, 0.1)
    ACTIONS["fall"][0](J, a, w, f1, ctx)


@A("fall_forward", "tombe face contre terre")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.4), f1)
    move(J["root"], "rotation_euler", 0, f0, r, PI / 2 - 0.05)
    loc(J["root"], f0, r, z=z0(J) + 0.13)
    arms(J, f0, r, fwd=2.8, out=0.3, elbow=0.0)


@A("lie", "allongé sur le dos (immobile) dès le début")
def _(J, a, f0, f1, ctx):
    kf(J["root"], "rotation_euler", 0, f0, -PI / 2 + 0.05)
    kf(J["root"], "location", 2, f0, z0(J) + 0.13)


@A("tpose", "T-pose (bras à l'horizontale, comme un bug de jeu vidéo)")
def _(J, a, f0, f1, ctx):
    arms(J, f0, f0 + 2, fwd=0.0, out=PI / 2, elbow=0.0)
    eyes(J, f0, f0 + 2, 1.0, 1.0)


@A("dab", "fait un dab")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.2), f1)
    arm(J, "l", f0, r, fwd=0.9, out=1.9, elbow=0.0)
    arm(J, "r", f0, r, fwd=1.2, out=-0.6, elbow=2.2)
    rot(J["head"], f0, r, x=0.4, z=-0.5)


@A("dance", "danse (hanches, bras et rebonds)")
def _(J, a, f0, f1, ctx):
    p = a.get("period", 0.5)
    arms(J, f0, f0 + 4, fwd=0.6, out=0.8, elbow=1.3)
    wiggle(J["spine"], "rotation_euler", 1, f0, f1, 0.18, p * 2, ctx.fps, base=0.0)
    wiggle(J["root"], "location", 2, f0, f1, 0.04, p, ctx.fps, base=z0(J) + 0.02)
    for s, ph in (("l", 1), ("r", -1)):
        if J.get(s + "_sh"):
            wiggle(J[s + "_sh"], "rotation_euler", 0, f0, f1, 0.6 * ph, p * 2, ctx.fps, base=-0.6)
    wiggle(J["head"], "rotation_euler", 1, f0, f1, 0.15, p * 2, ctx.fps, base=0.0)


@A("disco", "danse disco : doigt pointé haut puis bas")
def _(J, a, f0, f1, ctx):
    arm(J, "l", f0, f0 + 4, fwd=0.2, out=0.3, elbow=1.5)
    if J.get("r_sh"):
        arm(J, "r", f0, f0 + 4, fwd=1.8, out=0.8, elbow=0.0)
        wiggle(J["r_sh"], "rotation_euler", 0, f0 + 4, f1, 1.2, 0.8, ctx.fps, base=-1.6)
    wiggle(J["spine"], "rotation_euler", 1, f0, f1, 0.15, 0.8, ctx.fps, base=0.0)


@A("celebrate", "célèbre : sauts répétés, bras en l'air")
def _(J, a, f0, f1, ctx):
    arms(J, f0, f0 + ctx.f(0.2), fwd=0.4, out=2.6, elbow=0.3)
    mouth(J, f0, f0 + ctx.f(0.2), 2.4, 1.3)
    f = f0
    while f + ctx.f(0.45) <= f1:
        hop(J, f, f + ctx.f(0.45), 0.25)
        f += ctx.f(0.5)


@A("cheer", "encourage : poing qui pompe en l'air (side)")
def _(J, a, f0, f1, ctx):
    s = a.get("side", "r")
    arm(J, s, f0, f0 + ctx.f(0.2), fwd=2.4, out=0.3, elbow=0.8)
    if J.get(s + "_el"):
        wiggle(J[s + "_el"], "rotation_euler", 0, f0 + ctx.f(0.2), f1, 0.5, 0.4, ctx.fps)
    mouth(J, f0, f0 + ctx.f(0.2), 2.6, 1.2)


@A("clap", "applaudit")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.25), f1)
    arms(J, f0, r, fwd=1.2, out=0.0, elbow=0.9)
    for s, sgn in (("l", 1), ("r", -1)):
        if J.get(s + "_sh"):
            wiggle(J[s + "_sh"], "rotation_euler", 1, r, f1, 0.25 * sgn, 0.3, ctx.fps,
                   base=cur(J[s + "_sh"], "rotation_euler", 1))
    mouth(J, f0, r, 1.6, 1.3)


@A("flex", "montre ses muscles")
def _(J, a, f0, f1, ctx):
    r = min(f0 + ctx.f(0.3), f1)
    arms(J, f0, r, fwd=0.1, out=PI / 2, elbow=2.2, twist=-PI / 2)
    mouth(J, f0, r, 1.2, 1.4)
    brows(J, f0, r, tilt=0.2)


@A("tremble", "tremble de froid ou de peur (tout le corps)")
def _(J, a, f0, f1, ctx):
    wiggle(J["root"], "location", 0, f0, f1, 0.02, 0.1, ctx.fps, step=2)
    arms(J, f0, f0 + ctx.f(0.2), fwd=0.6, out=-0.3, elbow=1.8)


@A("shake", "secousse légère (vibration)")
def _(J, a, f0, f1, ctx):
    wiggle(J["root"], "location", 0, f0, f1, 0.02, 0.1, ctx.fps, step=2)


@A("wobble", "vacille comme une gelée (corps qui se déforme)")
def _(J, a, f0, f1, ctx):
    s = J["s"]
    for i, ph in ((0, 1), (1, 1), (2, -1)):
        wiggle(J["root"], "scale", i, f0, f1, 0.12 * s * ph, 0.3, ctx.fps, base=s)


# ================================================================ déplacements
@A("walk", "marche jusqu'à dest [x, y] (se tourne tout seul)")
def _(J, a, f0, f1, ctx):
    travel(J, a, f0, f1, ctx)
    walk_cycle(J, f0, f1, ctx)


@A("run", "court jusqu'à dest [x, y] (bras pliés, foulées rapides)")
def _(J, a, f0, f1, ctx):
    travel(J, a, f0, f1, ctx)
    arms(J, f0, f0 + 3, fwd=0.0, out=0.15, elbow=1.6)
    rot(J["spine"], f0, f0 + 3, x=-0.2)
    walk_cycle(J, f0, f1, ctx, period=0.4, amp=0.75, arms_amp=0.6)


@A("sneak", "avance en douce, accroupi, sur la pointe des pieds (dest)")
def _(J, a, f0, f1, ctx):
    travel(J, a, f0, f1, ctx)
    rot(J["spine"], f0, f0 + 4, x=-0.35)
    arms(J, f0, f0 + 4, fwd=0.9, out=0.2, elbow=1.6)
    loc(J["root"], f0, f0 + 4, z=z0(J) - 0.1)
    walk_cycle(J, f0, f1, ctx, period=1.2, amp=0.35, arms_amp=0)


@A("moonwalk", "moonwalk : glisse en arrière vers dest")
def _(J, a, f0, f1, ctx):
    travel(J, a, f0, f1, ctx, backward=True)
    walk_cycle(J, f0, f1, ctx, period=0.6, amp=0.25, arms_amp=0.2)


@A("slide", "glisse sans bouger les jambes jusqu'à dest (comme sur la glace)")
def _(J, a, f0, f1, ctx):
    loc(J["root"], f0, f1, x=a.get("dest", [0, 0])[0], y=a.get("dest", [0, 0])[1])
    arms(J, f0, f0 + 4, fwd=0.3, out=1.2, elbow=0.2)


@A("jump", "saute sur place (height)")
def _(J, a, f0, f1, ctx):
    hop(J, f0, f1, a.get("height", 0.4))
    arms(J, f0, (f0 + f1) // 2, fwd=0.3, out=1.6, elbow=0.3)
    for s in ("l", "r"):
        leg(J, s, f0, (f0 + f1) // 2, hip=0.3, knee=0.6)
        leg(J, s, (f0 + f1) // 2, f1, hip=0.0, knee=0.0)


@A("bounce", "rebondit en boucle comme une balle")
def _(J, a, f0, f1, ctx):
    f = f0
    while f + ctx.f(0.35) <= f1:
        hop(J, f, f + ctx.f(0.35), a.get("height", 0.3))
        f += ctx.f(0.38)


@A("backflip", "salto arrière")
def _(J, a, f0, f1, ctx):
    r = cur(J["root"], "rotation_euler", 0)
    kf(J["root"], "rotation_euler", 0, f0, r)
    kf(J["root"], "rotation_euler", 0, f1, r - 2 * PI)
    hop(J, f0, f1, a.get("height", 1.0))


@A("spin", "tourne sur lui-même (turns = nombre de tours)")
def _(J, a, f0, f1, ctx):
    r = cur(J["root"], "rotation_euler", 2)
    kf(J["root"], "rotation_euler", 2, f0, r)
    kf(J["root"], "rotation_euler", 2, f1, r + 2 * PI * a.get("turns", 2))
    arms(J, f0, f0 + 4, fwd=0.0, out=1.4, elbow=0.0)


@A("turn", "se tourne vers l'angle face (degrés)")
def _(J, a, f0, f1, ctx):
    move(J["root"], "rotation_euler", 2, f0, min(f0 + ctx.f(0.35), f1), math.radians(a.get("face", 0)))


@A("fly", "s'envole vers le ciel (height), bras écartés")
def _(J, a, f0, f1, ctx):
    arms(J, f0, f0 + ctx.f(0.3), fwd=0.2, out=1.5, elbow=0.0)
    loc(J["root"], f0, f1, z=z0(J) + a.get("height", 4.0))
    for s in ("l", "r"):
        leg(J, s, f0, f0 + ctx.f(0.3), hip=-0.2, knee=0.3)


@A("float", "lévite et flotte doucement (height)")
def _(J, a, f0, f1, ctx):
    h = a.get("height", 0.4)
    r = min(f0 + ctx.f(0.5), f1)
    loc(J["root"], f0, r, z=z0(J) + h)
    wiggle(J["root"], "location", 2, r, f1, 0.06, 1.2, ctx.fps, base=z0(J) + h)
    arms(J, f0, r, fwd=0.2, out=0.7, elbow=0.4)


@A("sink", "s'enfonce dans le sol ou dans un objet (depth) — pour se cacher")
def _(J, a, f0, f1, ctx):
    loc(J["root"], f0, f1, z=cur(J["root"], "location", 2) - a.get("depth", 1.2))


@A("rise", "surgit du sol ou d'un objet (depth)")
def _(J, a, f0, f1, ctx):
    z = z0(J)
    kf(J["root"], "location", 2, 1, z - a.get("depth", 1.2))
    kf(J["root"], "location", 2, f0, z - a.get("depth", 1.2))
    kf(J["root"], "location", 2, f1, z)


@A("enter", "entre dans le champ depuis le côté (from_side = left / right)")
def _(J, a, f0, f1, ctx):
    x1, y1 = J["at0"].x, J["at0"].y
    dx = -3.0 if a.get("from_side", "left") == "left" else 3.0
    kf(J["root"], "location", 0, 1, x1 + dx)
    kf(J["root"], "location", 1, 1, y1)
    travel(J, {"dest": [x1, y1]}, f0, f1, ctx)
    walk_cycle(J, f0, f1, ctx)
    move(J["root"], "rotation_euler", 2, f1, f1 + ctx.f(0.3), J["face0"])


@A("exit", "sort du champ en marchant (to_side = left / right)")
def _(J, a, f0, f1, ctx):
    root = J["root"]
    dx = -3.5 if a.get("to_side", "right") == "left" else 3.5
    travel(J, {"dest": [cur(root, "location", 0) + dx, cur(root, "location", 1)]}, f0, f1, ctx)
    walk_cycle(J, f0, f1, ctx)


@A("teleport", "disparaît puis réapparaît à dest [x, y]")
def _(J, a, f0, f1, ctx):
    mid = (f0 + f1) // 2
    scale_all(J, f0, mid, 0.0)
    x, y = a.get("dest", [0, 0])
    kf(J["root"], "location", 0, mid, x)
    kf(J["root"], "location", 1, mid, y)
    scale_all(J, mid, f1, 1.0)


# ================================================================ effets cartoon
@A("pop", "apparaît d'un coup (scale 0 → 1 avec rebond)")
def _(J, a, f0, f1, ctx):
    s = J["s"]
    for i in range(3):
        kf(J["root"], "scale", i, 1, 0.0)
        kf(J["root"], "scale", i, f0, 0.0)
        kf(J["root"], "scale", i, f0 + ctx.f(0.18), 1.15 * s)
        kf(J["root"], "scale", i, f0 + ctx.f(0.3), s)


@A("vanish", "disparaît d'un coup (scale → 0)")
def _(J, a, f0, f1, ctx):
    s = J["s"]
    for i in range(3):
        kf(J["root"], "scale", i, f0, s)
        kf(J["root"], "scale", i, f0 + ctx.f(0.1), 1.15 * s)
        kf(J["root"], "scale", i, f0 + ctx.f(0.25), 0.0)


@A("grow", "grandit (factor)")
def _(J, a, f0, f1, ctx):
    scale_all(J, f0, f1, a.get("factor", 2.0))


@A("shrink", "rapetisse (factor)")
def _(J, a, f0, f1, ctx):
    scale_all(J, f0, f1, a.get("factor", 0.4))


@A("squash", "s'écrase comme une crêpe puis reprend sa forme")
def _(J, a, f0, f1, ctx):
    s = J["s"]
    r = f0 + ctx.f(0.12)
    for i, v in ((0, 1.6), (1, 1.6), (2, 0.15)):
        move(J["root"], "scale", i, f0, r, s * v)
        move(J["root"], "scale", i, f1 - ctx.f(0.2), f1, s)


@A("inflate", "gonfle comme un ballon")
def _(J, a, f0, f1, ctx):
    s = J["s"]
    for i, v in ((0, 1.8), (1, 1.8), (2, 1.2)):
        move(J["root"], "scale", i, f0, f1, s * v)
    eyes(J, f0, f1, 1.3, 1.3)


@A("explode", "gonfle puis explose (disparaît avec un flash de scale)")
def _(J, a, f0, f1, ctx):
    s = J["s"]
    mid = f1 - ctx.f(0.12)
    for i in range(3):
        move(J["root"], "scale", i, f0, mid, s * 1.7)
        kf(J["root"], "scale", i, f1, 0.0)
    wiggle(J["root"], "location", 0, f0, mid, 0.03, 0.08, ctx.fps, step=2)


@A("stretch_tall", "s'étire en hauteur comme un élastique puis revient")
def _(J, a, f0, f1, ctx):
    s = J["s"]
    mid = (f0 + f1) // 2
    for i, v in ((0, 0.7), (1, 0.7), (2, 1.8)):
        move(J["root"], "scale", i, f0, mid, s * v)
        move(J["root"], "scale", i, mid, f1, s)


@A("still", "ne bouge plus du tout (fige le personnage)")
def _(J, a, f0, f1, ctx):
    pass
