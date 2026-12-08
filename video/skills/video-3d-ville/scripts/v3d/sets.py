"""Catalogue de décors. La caméra regarde vers +Y : le fond du décor est posé entre y = 1,5 et 6,
les personnages jouent autour de y = 0. Chaque décor choisit un ciel (jour, coucher, nuit, espace…)
que le plan peut changer avec "sky"."""
import math
import random

import bpy

from . import geo
from .geo import PI, block, box, cyl, glow, lamp, mat, metal, post, sphere, tex
from .props import build_prop

SETS = {}  # nom -> (fonction, description, ciel par défaut, intérieur ?)

# ciel : (haut, horizon, ambiance, force ambiance, énergie soleil, couleur soleil, élévation soleil °)
SKIES = {
    "day": ("#4f8fd0", "#cfe6f7", "#d6e6f5", 1.0, 3.2, "#fff6e8", 48),
    "sunset": ("#4a3f8f", "#ffad66", "#ffcf9e", 0.7, 2.4, "#ffb070", 18),
    "night": ("#070d24", "#1d2b52", "#3a4a78", 0.35, 0.35, "#9fb4ff", 50),
    "space": ("#000000", "#04040c", "#1a1a2a", 0.25, 3.0, "#ffffff", 35),
    "overcast": ("#8e9aa6", "#d3d9df", "#cfd6dc", 1.3, 0.9, "#ffffff", 60),
    "underwater": ("#06314f", "#1f8fb8", "#3aa0c2", 1.1, 1.8, "#bff2ff", 70),
    "indoor": ("#4f8fd0", "#cfe6f7", "#e8e4dc", 0.5, 1.9, "#fff6e8", 48),
    "storm": ("#141d26", "#3b4d5c", "#4a5c6b", 0.45, 0.5, "#c8d8ff", 40),
}


def S(name, desc, sky=None, indoor=False):
    def deco(fn):
        SETS[name] = (fn, desc, sky or ("indoor" if indoor else "day"), indoor)
        return fn
    return deco


def build_set(name, shot):
    if name not in SETS:
        raise SystemExit(f"décor inconnu : {name} (voir CATALOG.md)")
    fn, _, sky, indoor = SETS[name]
    sky = shot.get("sky", sky)
    world(sky)
    lights(sky, indoor)
    fn(shot)


# ---------------------------------------------------------------- ciel & lumière
def world(sky):
    top, horizon, amb, amb_s, *_ = SKIES[sky]
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    nt = w.node_tree
    bg, out = nt.nodes["Background"], nt.nodes["World Output"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.25, geo.lin(horizon)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 1.0, geo.lin(top)
    nt.links.new(tc.outputs["Window"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    flat = nt.nodes.new("ShaderNodeBackground")
    flat.inputs["Color"].default_value = geo.lin(amb)
    flat.inputs["Strength"].default_value = amb_s
    path = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(flat.outputs["Background"], mix.inputs[1])
    nt.links.new(bg.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if sky in ("night", "space", "storm"):
        rnd = random.Random(11)
        m = glow("#ffffff", 6)
        for _ in range(160):
            a, e = rnd.uniform(-1.2, 1.2), rnd.uniform(0.02 if sky == "space" else 0.12, 1.2)
            r = 160
            sphere(rnd.uniform(0.15, 0.4), (r * math.sin(a) * math.cos(e), r * math.cos(a) * math.cos(e), r * math.sin(e)),
                   m=m, seg=6)


def lights(sky, indoor):
    *_, energy, color, elev = SKIES[sky]
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = energy
    sun.color = geo.lin(color)[:3]
    sun.angle = math.radians(4)
    ob = bpy.data.objects.new("sun", sun)
    geo.COL.objects.link(ob)
    ob.rotation_euler = (math.radians(90 - elev), 0, math.radians(-32))
    if indoor:
        lamp("AREA", 90, (0, -1.5, 3.4), "#fff6e8", size=4)
    if sky in ("night", "space", "storm"):  # lumière d'appoint côté caméra pour garder les visages lisibles
        lamp("AREA", 120, (0, -5, 2.5), "#b8c8ff", size=3, rot=(math.radians(70), 0, 0))


# ---------------------------------------------------------------- sols & murs
def ground(m, size=160):
    box((size, size, 0.04), (0, 0, -0.02), m=m)


def grass():
    ground(tex("noise", "#4f9d35", "#6fbe4b", 2.5))


def sand(c1="#e8cf95", c2="#f3dfae"):
    ground(tex("noise", c1, c2, 3))


def snow():
    ground(tex("noise", "#e9f1f7", "#ffffff", 3))


def dirt():
    ground(tex("noise", "#8a6a45", "#a3825a", 4))


def asphalt():
    ground(tex("noise", "#45484d", "#5b5e63", 30))


def hills(c1="#79c257", c2="#86cc63"):
    sphere(1, (-16, 48, -7), c1, scale=(26, 12, 15), seg=48)
    sphere(1, (20, 55, -9), c2, scale=(32, 14, 17), seg=48)


def water(y0=6, color="#3d8fd6"):
    box((200, 120, 0.04), (0, y0 + 60, -0.01), m=mat(color, 0.08))


def room(floor_m, wall_m, back=1.8, width=10, height=8.0, sides=True):
    box((30, 30, 0.04), (0, 0, -0.02), m=floor_m)
    box((width, 0.2, height), (0, back + 0.1, height / 2), m=wall_m)
    if sides:
        for x in (-width / 2, width / 2):
            box((0.2, 12, height), (x, back - 6, height / 2), m=wall_m)
    box((width, 0.05, 0.12), (0, back - 0.02, 0.06), "#f5f5f5")


def wall_mat(shot, default):
    return mat(shot["wall_color"]) if shot.get("wall_color") else default


def put(t, x=0, y=0, z=0, rot=0, scale=1.0, **kw):
    ob = build_prop(dict(type=t, scale=scale, **kw))
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(rot))
    return ob


def road_strip(y=3.9, w=4.4):
    box((120, w, 0.03), (0, y, 0), m=tex("noise", "#45484d", "#5b5e63", 30))
    for x in range(-60, 60, 5):
        box((2.2, 0.12, 0.034), (x, y, 0), "#f2f2f2")


def skyline(y=40, lit=False):
    rnd = random.Random(2)
    for k in range(14):
        h = rnd.choice([3, 4, 5, 6, 8])
        put("building", -45 + k * 7, y + rnd.uniform(0, 8), 0, scale=1.0,
            color=rnd.choice(["#c9b79c", "#b0bec5", "#d7ccc8", "#90a4ae", "#e0d5c1"]), floors=h, lit=lit)


# ================================================================ extérieurs
@S("field", "prairie verte et collines")
def _(s):
    grass()
    hills()


@S("road", "bord d'autoroute : herbe, glissière, asphalte, collines")
def _(s):
    grass()
    hills()
    box((120, 4.4, 0.03), (0, 3.9, 0), m=tex("noise", "#45484d", "#5b5e63", 30))
    for y in (1.85, 5.95):
        box((120, 0.12, 0.034), (0, y, 0), "#f2f2f2")
    for x in range(-60, 60, 5):
        box((2.2, 0.12, 0.034), (x, 3.9, 0), "#f2f2f2")
    box((120, 0.05, 0.22), (0, 1.5, 0.62), m=mat("#d6dade", 0.35, 0.6))
    for x in range(-60, 60, 2):
        block((0.07, 0.07, 0.62), (x, 1.56, 0), m=mat("#b9bec4", 0.4, 0.5))


@S("street", "rue résidentielle : trottoir et maison à bardage")
def _(s):
    grass()
    hills()
    box((60, 2.4, 0.06), (0, 1.3, 0.03), "#d3d6d9")
    for x in range(-30, 30, 2):
        box((0.03, 2.4, 0.065), (x, 1.3, 0.03), "#b8bcc0")
    put("house", 0, 4.2, color=s.get("house_color"))


@S("city", "centre-ville : immeubles, trottoir, lampadaires, route")
def _(s):
    asphalt()
    box((80, 3.0, 0.15), (0, 2.5, 0.075), "#cfd3d6")
    for k, (x, col) in enumerate(((-9, "#d7c6a8"), (-3, "#b0bec5"), (3, "#e0d5c1"), (9, "#c9a99a"))):
        put("building", x, 4.0, color=col, floors=4 + k % 3)
    for x in (-4.5, 1.5, 7.5):
        put("streetlight", x, 1.5, 0.15)
    for x in range(-40, 40, 5):
        box((2.2, 0.12, 0.03), (x, -2.5, 0), "#f2f2f2")


@S("city_night", "ville la nuit : fenêtres allumées, lampadaires", "night")
def _(s):
    asphalt()
    box((80, 3.0, 0.15), (0, 2.5, 0.075), "#9ea3a8")
    for k, x in enumerate((-9, -3, 3, 9)):
        put("building", x, 4.0, color=["#5d5a6b", "#4b5563", "#6b5b5b", "#505a6b"][k], floors=4 + k % 3, lit=True)
    for x in (-4.5, 1.5, 7.5):
        put("streetlight", x, 1.5, 0.15)
        lamp("POINT", 300, (x, 0.9, 3.9), "#ffd9a0", size=0.5)
    skyline(45, lit=True)


@S("park", "parc : pelouse, allée, arbres, banc, lampadaire")
def _(s):
    grass()
    hills()
    box((80, 1.6, 0.03), (0, 1.6, 0.0), m=tex("noise", "#d9c7a0", "#cbb68a", 6))
    put("bench", -1.2, 2.8, rot=0)
    put("streetlight", 1.6, 2.8)
    for x, y in ((-4, 5), (3.5, 6), (-1, 9), (6, 4.5), (-7, 7)):
        put("tree", x, y)
    put("bush", 2.5, 3.2)


@S("playground", "aire de jeux : toboggan, balançoire, bac à sable")
def _(s):
    grass()
    hills()
    put("slide", -2.2, 3.5)
    put("swing", 2.0, 3.8)
    block((2.5, 2.0, 0.15), (0, 6, 0), "#a0662f")
    box((2.3, 1.8, 0.05), (0, 6, 0.14), m=tex("noise", "#e8cf95", "#f3dfae", 3))
    put("tree", 5, 7)


@S("beach", "plage : sable, mer, parasol, palmier")
def _(s):
    sand()
    water(4, "#2fa3d6")
    put("parasol", 1.8, 2.0)
    put("palm", -3.0, 3.0)
    put("sandcastle", -0.9, 1.6, scale=0.8)
    box((1.8, 0.9, 0.02), (1.8, 1.2, 0.01), "#e53935")


@S("desert", "désert : dunes, cactus, soleil écrasant")
def _(s):
    sand("#e2b66d", "#efc985")
    for x, y, r in ((-15, 40, 12), (12, 50, 16), (0, 70, 20)):
        sphere(1, (x, y, -r * 0.6), "#e8bf78", scale=(r * 1.6, r, r))
    put("cactus", -2.0, 3.0)
    put("cactus", 2.8, 5.0, scale=1.3)
    put("rock", 1.2, 2.2)
    put("sun", 6, 60, 25, scale=4)


@S("snow", "montagne enneigée : neige, sapins, bonhomme de neige", "overcast")
def _(s):
    snow()
    for x in (-25, 20):
        put("mountain", x, 70, scale=1.6)
    for x, y in ((-3, 4), (3.5, 5), (-6, 8), (6, 9), (0, 12)):
        put("pine", x, y, snow=True)
    put("snowman", 2.0, 2.2)


@S("forest", "forêt : sapins et feuillus, chemin de terre")
def _(s):
    grass()
    box((3, 80, 0.02), (0, 20, 0.0), m=tex("noise", "#8a6a45", "#a3825a", 4))
    rnd = random.Random(8)
    for k in range(26):
        x = rnd.choice([-1, 1]) * rnd.uniform(2.2, 12)
        y = rnd.uniform(1.5, 30)
        put("pine" if k % 2 else "tree", x, y, scale=rnd.uniform(0.9, 1.6))
    put("mushroom", 1.5, 1.8, scale=0.5)


@S("mountain", "haute montagne : rochers, sommets enneigés")
def _(s):
    ground(tex("noise", "#7d8a6a", "#94a07e", 3))
    for x, y, sc in ((-20, 60, 1.8), (10, 50, 1.4), (30, 75, 2.0)):
        put("mountain", x, y, scale=sc)
    for x, y in ((-2, 3), (2.5, 4), (4, 2)):
        put("rock", x, y, scale=1.2)


@S("lake", "lac : berge, canards, barque, roseaux")
def _(s):
    grass()
    hills()
    water(2.5, "#3d8fd6")
    put("boat", 2.0, 5.0)
    put("duck", -1.2, 3.4, scale=1.2)
    put("duck", -0.4, 4.2)
    for x in (-3.5, -3.0, 3.6):
        put("seaweed", x, 2.4, scale=1.2, color="#5b8c3a")


@S("farm", "ferme : grange, clôture, bottes de foin, tracteur")
def _(s):
    grass()
    hills()
    put("barn", 1.5, 6)
    put("fence", -3, 2.5)
    put("hay", -1.6, 3.6, rot=20)
    put("hay", 3.8, 3.0, rot=-30)
    put("tractor", 5.0, 5.5, rot=-30)


@S("garden", "jardin : pelouse, fleurs, nain de jardin, maison derrière")
def _(s):
    grass()
    put("house", 0, 5.5, color=s.get("house_color", "#f3e3c3"))
    put("fence", -2.5, 3.0)
    put("fence", 2.5, 3.0)
    for k in range(7):
        put("flower", -2.6 + k * 0.85, 2.3, color=["#ec407a", "#fdd835", "#7e57c2", "#ff7043"][k % 4])
    put("gnome", 1.5, 1.6)


@S("parking", "parking : places tracées, voitures")
def _(s):
    asphalt()
    for x in range(-12, 13, 3):
        box((0.12, 5, 0.03), (x, 4, 0), "#f2f2f2")
    for x, col in ((-7.5, "#1e88e5"), (-1.5, "#e53935"), (4.5, "#ffffff"), (7.5, "#fdd835")):
        put("car", x, 4.2, rot=90, color=col)
    skyline(40)


@S("gas_station", "station-service : auvent, pompes")
def _(s):
    asphalt()
    hills()
    put("canopy", 0, 4)
    for x in (-1.5, 1.5):
        put("gas_pump", x, 4)
    put("car", -3.5, 4.5, rot=90, color="#1e88e5")
    put("shop", 6, 9, text="MARKET")


@S("bus_stop", "arrêt de bus : abribus, trottoir, route")
def _(s):
    grass()
    hills()
    box((60, 2.6, 0.15), (0, 1.8, 0.075), "#cfd3d6")
    put("bus_shelter", 0, 2.3, 0.15, text=s.get("stop_name", "MAIRIE"))
    road_strip(5.2, 4.0)
    put("sign", 2.2, 1.0, 0.15, text="BUS")


@S("train_station", "quai de gare : voie, TGV, horloge")
def _(s):
    box((60, 4, 1.0), (0, 0, -0.5), "#cfd3d6")
    box((60, 0.3, 0.02), (0, 1.75, 0.0), "#fdd835")
    box((60, 20, 0.04), (0, 12, -1.0), m=tex("noise", "#6d6d6d", "#8a8a8a", 10))
    put("rails", 0, 4.0, -1.0)
    put("train", 0, 4.0, -1.0)
    post(0.08, 3, (2.5, 0.8, 0), "#3a3f45")
    put("clock", 2.5, 0.75, 3.2)


@S("construction", "chantier : terre, grue, cônes, barrières, briques")
def _(s):
    dirt()
    hills("#9aa66a", "#a9b47a")
    put("crane", 4, 12)
    put("barrier", -1.5, 2.5)
    put("cone", 1.2, 1.8)
    put("cone", 2.0, 2.4)
    put("bricks", 3.2, 3.5)
    put("ladder", -3.5, 3.5)


@S("stadium", "stade de foot : pelouse rayée, cage, tribunes")
def _(s):
    ground(tex("bands_x", "#3f9b3f", "#4caf50", 0.12))
    box((0.1, 40, 0.01), (0, 0, 0.01), "#ffffff")
    put("goal", 0, 6)
    for k in range(6):
        block((60, 2, 1.0 + k), (0, 12 + k * 2, 0), ["#1e3a8a", "#e53935"][k % 2])


@S("space", "espace : étoiles, planète à anneau", "space")
def _(s):
    box((40, 40, 0.2), (0, 0, -0.1), m=tex("noise", "#4a4a55", "#6a6a75", 3))
    put("planet", 8, 60, 14, scale=3)
    put("earth", -14, 80, 22, scale=2)


@S("moon", "surface lunaire : cratères, fusée, Terre au loin", "space")
def _(s):
    ground(tex("noise", "#8c8c8c", "#b5b5b5", 6))
    rnd = random.Random(6)
    for _ in range(14):
        x, y = rnd.uniform(-10, 10), rnd.uniform(2, 25)
        geo.torus(rnd.uniform(0.6, 1.8), 0.15, (x, y, 0), "#9e9e9e")
    put("rocket", 3.5, 6)
    put("earth", -10, 70, 18, scale=2.5)
    put("flag", -1.8, 3.0)


@S("underwater", "fond marin : sable, algues, poissons, bulles", "underwater")
def _(s):
    sand("#c9b27a", "#d9c28a")
    for x in (-3, -1.5, 2, 3.5):
        put("seaweed", x, 3.5 + abs(x) * 0.5, scale=1.5)
    for x, z, col in ((-1.5, 1.8, "#ff8f00"), (1.8, 2.4, "#e91e63"), (0.5, 3.0, "#fdd835")):
        put("fish", x, 3.0, z, color=col, rot=180 if x > 0 else 0)
    put("treasure", 2.5, 4.0)
    put("rock", -3, 6, scale=2)
    rnd = random.Random(4)
    for _ in range(25):
        sphere(rnd.uniform(0.03, 0.08), (rnd.uniform(-4, 4), rnd.uniform(1.5, 6), rnd.uniform(0.3, 4)), m=geo.glass("#e0f7ff"))


@S("rooftop", "toit-terrasse : béton, parapet, ville au loin, antenne")
def _(s):
    ground(tex("noise", "#9e9e9e", "#b0b0b0", 10))
    block((20, 0.3, 1.1), (0, 2.5, 0), "#bdbdbd")
    put("box", 3.5, 4, size=[1.5, 1.5, 1.2], color="#9aa0a6")
    post(0.05, 4, (-3, 4, 0), "#555555")
    skyline(20)


@S("village_square", "place de village : pavés, fontaine, maisons")
def _(s):
    ground(tex("noise", "#b9a88f", "#cdbda4", 18))
    put("fountain", 0, 4.5)
    for x, col in ((-7, "#f3e3c3"), (7, "#e9d8c4")):
        put("house", x, 9, color=col)
    put("bench", 3, 2.6)
    put("streetlight", -3, 2.6)


@S("market", "marché : étals colorés, caisses de fruits")
def _(s):
    ground(tex("noise", "#b9a88f", "#cdbda4", 18))
    for x, col in ((-2.6, "#e53935"), (0, "#1e88e5"), (2.6, "#43a047")):
        put("stall", x, 3, color=col)
    put("crate", -1.3, 1.6, scale=0.8)
    put("crate", 1.5, 1.5, scale=0.8)
    put("building", 0, 9, floors=3, color="#e0d5c1")


@S("school_yard", "cour d'école : bâtiment, panier de basket")
def _(s):
    asphalt()
    put("building", 0, 7, floors=2, color="#f0d9a8", text="ÉCOLE")
    put("hoop", 3.5, 3.5)
    put("tree", -4, 4)
    for x in range(-6, 7, 2):
        box((0.9, 0.9, 0.01), (x, 1.5, 0.005), ["#e53935", "#fdd835", "#1e88e5"][x % 3])


@S("airport", "piste d'aéroport : avion, tour de contrôle")
def _(s):
    asphalt()
    for x in range(-40, 40, 6):
        box((3, 0.3, 0.03), (x, 8, 0), "#f2f2f2")
    put("airplane", 0, 10, rot=0)
    put("tower", -14, 25)
    put("cone", 2.5, 2.0)
    hills("#86a96a", "#93b477")


@S("harbor", "port : quai en bois, mer, bateau, caisses")
def _(s):
    box((40, 4, 0.3), (0, 0, -0.15), m=tex("bands_x", "#a0662f", "#8a5a3b", 2))
    water(2, "#2f7fc0")
    box((40, 60, 0.04), (0, 30, -0.8), m=mat("#2f7fc0", 0.08))
    put("boat", 1.5, 3.5, -0.4, scale=1.8)
    put("crate", -2.0, 1.2)
    put("crate", -2.4, 1.6, 0.5, rot=20)
    for x in (-4, 0, 4):
        post(0.12, 1.0, (x, 1.9, -0.2), "#6b4423")


@S("island", "île déserte : sable, palmier, mer tout autour")
def _(s):
    box((200, 200, 0.04), (0, 0, -0.06), m=mat("#2fa3d6", 0.08))
    sphere(1, (0, 3, -1.0), "#f0d9a0", scale=(6, 6, 1.1), seg=48)
    put("palm", 1.5, 4, 0.05)
    put("treasure", -1.5, 4.0, 0.05, scale=0.8)


@S("camping", "camping au coucher du soleil : tente, feu de camp, sapins", "sunset")
def _(s):
    grass()
    hills("#5d8f45", "#6a9a50")
    put("tent", 1.8, 3.5, rot=-15)
    put("campfire", -0.8, 2.0)
    for x, y in ((-4, 6), (4, 8), (-1, 10), (6, 5)):
        put("pine", x, y)


@S("volcano", "volcan en éruption", "sunset")
def _(s):
    ground(tex("noise", "#3e2723", "#5d4037", 4))
    put("volcano", 0, 45)
    for x, y in ((-2.5, 3), (2.5, 4)):
        put("rock", x, y, color="#4e342e")


@S("cemetery", "cimetière la nuit (humour noir léger)", "night")
def _(s):
    grass()
    for k in range(5):
        put("tombstone", -4 + k * 2, 3.5 + (k % 2) * 1.5, text="RIP")
    put("tree", 5, 6, color="#3e4a3a")
    put("moon", -6, 50, 22, scale=4)


# ================================================================ intérieurs
@S("office", "bureau : mur crépi, bureau blanc, climatiseur", indoor=True)
def _(s):
    room(mat("#d9d9d9"), wall_mat(s, tex("noise", "#cfcdc8", "#e2e0db", 60)))
    box((0.9, 0.22, 0.42), (1.6, 1.62, 2.3), "#f3f3f3", bevel=0.05)
    put("table", 0, 1.0, color="#f4f4f4", scale=1.0)


@S("open_space", "open space : bureaux avec écrans, plantes", indoor=True)
def _(s):
    room(tex("noise", "#8d97a3", "#9aa4b0", 20), wall_mat(s, mat("#eef0f2")), width=14)
    for x in (-3, 0, 3):
        put("desk", x, 1.0)
        put("computer", x, 1.05, 0.76, text="EXCEL")
    put("plant", -5.5, 1.3)
    put("plant", 5.5, 1.3)


@S("living_room", "salon : papier peint rayé, parquet, canapé vert", indoor=True)
def _(s):
    room(tex("bands_x", "#8a5a3b", "#7b4f33", 3), wall_mat(s, tex("bands_x", "#efe5cc", "#e2d6b8", 5)))
    put("sofa", 0, 1.15, color=s.get("sofa_color"))
    put("lamp", 1.9, 1.3)
    put("frame", -1.0, 1.68, 2.3)
    put("plant", -1.9, 1.3)


@S("kitchen", "cuisine : frigo, cuisinière, évier, carrelage", indoor=True)
def _(s):
    room(tex("checker", "#e8e3da", "#cfc7b8", 6), wall_mat(s, tex("checker", "#ffffff", "#e9eef2", 12)))
    put("fridge", -2.2, 1.35)
    put("oven", -1.0, 1.4)
    put("sink", 0.3, 1.4)
    block((1.6, 0.65, 0.9), (1.6, 1.4, 0), "#ffffff", bevel=0.02)
    block((1.65, 0.7, 0.05), (1.6, 1.4, 0.9), "#3e4349")
    put("table", 0.6, -1.2, color="#c58b4e")


@S("bedroom", "chambre : lit, lampe, armoire", indoor=True)
def _(s):
    room(tex("bands_x", "#a57448", "#946540", 3), wall_mat(s, mat("#c9d8e8")))
    put("bed", 0, 0.3)
    put("wardrobe", 2.6, 1.4)
    put("lamp", -1.4, 1.4)
    put("frame", 0, 1.68, 2.4, color="#f4a261")


@S("bathroom", "salle de bain : carrelage, WC, baignoire, lavabo, miroir", indoor=True)
def _(s):
    room(tex("checker", "#ffffff", "#cfe3ef", 8), wall_mat(s, tex("checker", "#e3f2fd", "#bbdefb", 10)))
    put("toilet", -1.4, 1.45)
    put("bathtub", 1.4, 1.3)
    put("sink", 0, 1.5, scale=0.8)
    put("mirror", 0, 1.67, 1.6)
    put("toilet_paper", -0.9, 1.6, 0.6)


@S("classroom", "salle de classe : tableau noir, pupitres", indoor=True)
def _(s):
    room(tex("bands_x", "#c49a6c", "#b58b5f", 3), wall_mat(s, mat("#f3e7c9")))
    put("blackboard", 0, 1.65, text=s.get("board_text", ""))
    put("desk", 2.6, 0.8, color="#8a5a3b")
    for x in (-2.0, 0.0, 2.0):
        put("desk", x, -1.6)
        put("chair", x, -1.2, rot=180)
    put("clock", 2.6, 1.68, 3.0)


@S("supermarket", "supermarché : rayons garnis, caisse, caddie", indoor=True)
def _(s):
    room(tex("checker", "#f2f2f2", "#e0e0e0", 6), wall_mat(s, mat("#eef0f2")), width=14)
    for x in (-2.5, 2.5):
        put("shelf", x, 1.3)
    put("checkout", 5.0, -0.5, rot=90)
    put("cart", -0.5, 1.6, rot=20)


@S("restaurant", "restaurant : tables nappées, chaises, cadres", indoor=True)
def _(s):
    room(tex("checker", "#5d4037", "#6d4c41", 4), wall_mat(s, mat("#8e3b3b")))
    for x in (-2.0, 2.0):
        put("table", x, 0.8, color="#ffffff")
        put("chair", x - 0.5, 0.8, rot=90)
        put("chair", x + 0.5, 0.8, rot=-90)
        put("wine", x, 0.8, 0.86, scale=1.0)
    put("frame", 0, 1.68, 2.3)


@S("bakery", "boulangerie : vitrine de pains, comptoir", indoor=True)
def _(s):
    room(tex("checker", "#e8d5b5", "#d9c29d", 6), wall_mat(s, mat("#f6e7c8")))
    put("display_case", -0.8, 1.0)
    put("cash_register", 1.0, 1.0, 0.9)
    block((1.0, 0.6, 0.9), (1.0, 1.0, 0), "#c08a4e", bevel=0.02)
    put("sign", 0, 1.6, 1.4, text=s.get("shop_name", "BOULANGERIE"), color="#8a5a3b", scale=1.0)


@S("hospital", "chambre d'hôpital : lit, rideau, moniteur cardiaque", indoor=True)
def _(s):
    room(tex("checker", "#e0f2f1", "#cfe8e6", 6), wall_mat(s, mat("#e8f5e9")))
    put("hospital_bed", 0, 0.3)
    put("curtain", 2.3, 0.8)
    put("monitor", -1.3, 1.5, 1.6, text="BPM 72", color="#2e7d32", scale=0.6)
    post(0.02, 1.3, (-1.3, 1.5, 0), "#9aa0a6")


@S("police_station", "commissariat : guichet POLICE, drapeau", indoor=True)
def _(s):
    room(tex("checker", "#cfd8dc", "#b0bec5", 6), wall_mat(s, mat("#dfe6ea")))
    put("counter", 0, 1.1, text="POLICE", color="#c5cae9")
    put("flag", 2.8, 1.4)
    put("bench", -2.6, 0.2, rot=90)
    put("frame", -1.8, 1.68, 2.4, color="#1e3a8a")


@S("courtroom", "tribunal : estrade du juge, boiseries", indoor=True)
def _(s):
    room(tex("bands_x", "#6b4423", "#5d3b1e", 3), wall_mat(s, tex("bands_x", "#8a5a3b", "#7a4e33", 2)))
    put("judge_bench", 0, 1.1, text="JUSTICE")
    put("flag", 2.8, 1.5)
    put("podium", -1.8, -0.4)


@S("tv_studio", "plateau de JT : bureau présentateur, écran géant, projecteurs", indoor=True)
def _(s):
    room(mat("#1c1c22", 0.3), wall_mat(s, glow("#1e4fa8", 0.6)))
    put("news_desk", 0, 0.9, text=s.get("show_name", "JT 20H"))
    put("tv", 0, 1.6, 0.6, scale=1.6, text=s.get("screen_text", "FLASH INFO"), color="#c62828")
    for x in (-3, 3):
        put("spotlight", x, -2, rot=180 + (25 if x > 0 else -25))


@S("gym", "salle de sport : banc de muscu, tapis, miroirs", indoor=True)
def _(s):
    room(tex("noise", "#3a3a3a", "#454545", 20), wall_mat(s, mat("#eceff1")))
    put("bench_press", 1.5, 1.0, rot=90)
    put("gym_mat", -1.5, 0.5)
    put("mirror", -1.5, 1.67, 1.5, scale=2.5)
    put("dumbbell", -0.4, 1.3, 0.06)


@S("library", "bibliothèque : rayonnages, table de lecture", indoor=True)
def _(s):
    room(tex("bands_x", "#8a5a3b", "#7b4f33", 3), wall_mat(s, mat("#e8dcc4")))
    for x in (-2.5, -1.2, 1.2, 2.5):
        put("bookshelf", x, 1.5)
    put("table", 0, 0.4, color="#8a5a3b")
    put("book", 0.2, 0.4, 0.79, rot=20)


@S("town_hall", "mairie / préfecture : guichets, borne à tickets, écran d'appel", indoor=True)
def _(s):
    room(tex("checker", "#eceff1", "#cfd8dc", 6), wall_mat(s, mat("#e3e8ea")), width=14)
    put("counter", -1.5, 1.1, text=s.get("counter_text", "GUICHET 3"), color="#e8eaf6")
    put("counter", 2.0, 1.1, text="ACCUEIL", color="#e8eaf6", scale=0.9)
    put("ticket_machine", 4.2, 0.6)
    put("queue_display", 0, 1.65, 3.4)
    put("flag", -5.5, 1.4)


@S("bank", "banque : guichet, distributeur, porte de coffre", indoor=True)
def _(s):
    room(tex("checker", "#f5f5f5", "#e0e0e0", 4), wall_mat(s, mat("#e8e0cc")))
    put("counter", -1.5, 1.1, text="BANQUE", color="#fff8e1")
    put("atm", 2.0, 1.45)
    put("vault", 3.6, 1.66, 1.3, scale=0.8)


@S("cinema", "salle de cinéma vue depuis l'écran : gradins de fauteuils rouges face caméra, éclairés par l'écran "
                "(s'asseoir : at [x, 0.35], pose sit, seat none)", indoor=True)
def _(s):
    room(mat("#2b1a1a", 0.8), wall_mat(s, mat("#3a1515", 0.9)), back=5.0, width=14)
    for k in range(4):
        block((14, 1.2, k * 0.3), (0, 0.55 + k * 1.2, 0), "#3b2020")
        put("cinema_seat", -1.25, 0.6 + k * 1.2, k * 0.3)
        put("cinema_seat", 1.25, 0.6 + k * 1.2, k * 0.3)
    lamp("AREA", 200, (0, -4, 2.0), "#cfe3ff", size=5, rot=(math.radians(80), 0, 0))


@S("elevator", "ascenseur : parois métal, boutons", indoor=True)
def _(s):
    room(mat("#3a3a3a"), wall_mat(s, metal("#b0b6bd")), width=2.6, back=1.2)
    for k in range(6):
        cyl(0.04, 0.02, (1.15, 0.4, 1.0 + k * 0.12), m=glow("#ffd54f", 1), rot=(0, PI / 2, 0))
    box((1.0, 0.02, 0.4), (0, 1.08, 2.4), m=glow("#ff5252", 1))


@S("garage", "garage : voiture, établi, étagère d'outils", indoor=True)
def _(s):
    room(tex("noise", "#7d7d7d", "#8f8f8f", 10), wall_mat(s, mat("#cfd2d6")), width=12)
    put("car", -1.0, 0.8, rot=90, color=s.get("car_color", "#1e88e5"))
    block((2.0, 0.6, 0.9), (3.5, 1.4, 0), "#8a5a3b")
    put("hammer", 3.2, 1.4, 0.95, rot=60)
    put("ladder", 4.6, 1.4)


@S("laundromat", "laverie : rangée de machines à laver", indoor=True)
def _(s):
    room(tex("checker", "#ffffff", "#bbdefb", 6), wall_mat(s, mat("#e1f5fe")), width=12)
    for k in range(6):
        put("washing_machine", -3.0 + k * 0.65, 1.4)
    put("chair", 3.4, 0.5, rot=-90)


@S("metro", "rame de métro : sièges, barres, fenêtres", indoor=True)
def _(s):
    room(tex("noise", "#5d6d7e", "#6c7a89", 20), wall_mat(s, mat("#dfe6ea")), width=3.0, back=1.3)
    for k in range(5):
        box((0.9, 0.05, 0.7), (-1.0 + k * 0.5, 1.18, 1.6), "#1c2833")
    put("plane_seat", 0, 0.8, color="#1565c0")
    for x in (-1.2, 1.2):
        post(0.025, 2.4, (x, -0.2, 0), m=metal("#d9dde2"))


@S("airplane_cabin", "cabine d'avion : rangées de sièges, hublots", indoor=True)
def _(s):
    room(tex("noise", "#455a64", "#546e7a", 20), wall_mat(s, mat("#eceff1")), width=4.2, back=2.5)
    for k in range(3):
        put("plane_seat", -1.0, 1.5 - k * 1.0, rot=0)
        put("plane_seat", 1.2, 1.5 - k * 1.0, rot=0)
    for y in (1.0, 0.0, -1.0):
        sphere(0.17, (-2.0, y, 1.5), "#9be7ff", scale=(0.3, 1, 1.3))


@S("waiting_room", "salle d'attente : chaises alignées, écran de numéro, plante", indoor=True)
def _(s):
    room(tex("checker", "#eceff1", "#cfd8dc", 6), wall_mat(s, mat("#e0f2f1")))
    for k in range(5):
        put("chair", -2.4 + k * 0.6, 1.2, color="#1e88e5")
    put("queue_display", 1.8, 1.65, 2.4)
    put("plant", 2.8, 1.3)
    put("clock", -1.2, 1.68, 2.6)


@S("prison", "cellule de prison : barreaux, lit de camp", indoor=True)
def _(s):
    room(mat("#7d7d7d"), wall_mat(s, tex("noise", "#9e9e9e", "#b0b0b0", 30)), width=4, back=1.6)
    put("bed", 1.0, 0.6, scale=0.8, color="#78909c")
    put("toilet", -1.4, 1.2, scale=0.9)
    box((0.6, 0.05, 0.4), (0, 1.48, 2.6), "#263238")


@S("fast_food", "fast-food : comptoir, menus lumineux, plateaux", indoor=True)
def _(s):
    room(tex("checker", "#ffffff", "#e53935", 6), wall_mat(s, mat("#fff3e0")))
    put("counter", 0, 1.1, color="#e53935")
    put("menu_board", 0, 1.65, 2.6, text=s.get("menu_text", "MENU"))
    put("tray", -0.5, 1.1, 1.06)
    put("cash_register", 0.6, 1.1, 1.05)


@S("hair_salon", "salon de coiffure : fauteuils, miroirs", indoor=True)
def _(s):
    room(tex("checker", "#212121", "#f5f5f5", 6), wall_mat(s, mat("#fce4ec")))
    for x in (-1.5, 1.5):
        put("armchair", x, 1.0, color="#212121", scale=0.8)
        put("mirror", x, 1.67, 1.6, scale=1.4)


@S("museum", "musée : tableaux, socle avec buste", indoor=True)
def _(s):
    room(tex("checker", "#eeeeee", "#e0e0e0", 4), wall_mat(s, mat("#f5f5f5")), width=12)
    for x, col in ((-2.5, "#7fb3d5"), (0, "#f5b041"), (2.5, "#a569bd")):
        put("frame", x, 1.68, 2.0, color=col, scale=1.4)
    put("pedestal", 1.2, 0.2, text=s.get("label", "CHEF-D'ŒUVRE"))


@S("attic", "grenier : poutres, cartons, vieux fauteuil", indoor=True)
def _(s):
    room(tex("bands_x", "#9c7b56", "#8a6a48", 2), wall_mat(s, tex("bands_z", "#a07a52", "#8f6b45", 3)))
    for x in (-2, 0, 2):
        box((0.25, 8, 0.25), (x, -2, 3.2), "#6b4423")
    put("box", -1.6, 1.2, size=[0.6, 0.5, 0.5], color="#c9a46c", text="NOËL")
    put("box", -1.2, 1.3, 0.5, size=[0.5, 0.4, 0.4], color="#c9a46c")
    put("armchair", 1.5, 1.0, color="#7d5a50")


@S("cellar", "cave : murs de pierre, bouteilles, tonneau", indoor=True)
def _(s):
    room(tex("noise", "#5d5045", "#6d5f53", 10), wall_mat(s, tex("noise", "#7a6a5a", "#8f7d6b", 25)))
    cyl(0.5, 1.0, (1.8, 1.1, 0.5), m=tex("bands_z", "#8a5a3b", "#6b4423", 3), rot=(0, PI / 2, 0))
    for k in range(5):
        put("wine", -2.4 + k * 0.25, 1.5, 0.95, color="#3d1420")
    block((1.6, 0.4, 0.06), (-1.9, 1.5, 0.82), "#6b4423")


@S("castle", "salle de château : pierre, trône, drapeaux", indoor=True)
def _(s):
    room(tex("noise", "#8d8d8d", "#a0a0a0", 8), wall_mat(s, tex("noise", "#9e9e9e", "#b5b5b5", 6)), width=12)
    block((1.2, 1.0, 0.5), (0, 1.0, 0), "#7b1fa2")
    put("armchair", 0, 1.1, 0.5, color="#c62828")
    put("crown", 0, 1.0, 1.55, scale=1.5)
    for x in (-2.5, 2.5):
        box((1.0, 0.05, 2.0), (x, 1.68, 2.6), "#c62828")
        box((0.3, 0.06, 2.0), (x, 1.66, 2.6), "#fdd835")


@S("studio", "fond uni coloré (set_color) — idéal pour isoler un personnage", indoor=False)
def _(s):
    c = s.get("set_color", "#f3c74f")
    box((80, 80, 0.04), (0, 0, -0.02), c)
    box((60, 0.2, 30), (0, 4, 15), c)
