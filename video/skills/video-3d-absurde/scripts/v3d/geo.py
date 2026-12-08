"""Briques de base : matériaux, formes (bmesh), texte 3D, images clés."""
import math

import bmesh
import bpy
from mathutils import Vector

COL = None
FONT = None
MATS = {}
STATE = {}
PI = math.pi


def init(font_file):
    global COL, FONT
    COL = bpy.context.scene.collection
    MATS.clear()
    STATE.clear()
    FONT = bpy.data.fonts.load(str(font_file)) if font_file.exists() else None


# ---------------------------------------------------------------- matériaux
def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def _bsdf(m):
    if m.node_tree is None:  # Blender < 5 : les nœuds ne sont pas créés d'office
        m.use_nodes = True
    return m.node_tree.nodes["Principled BSDF"]


def mat(color, rough=0.55, metal=0.0, emit=0.0, alpha=1.0):
    key = (color, rough, metal, emit, alpha)
    if key not in MATS:
        m = bpy.data.materials.new(f"m{len(MATS)}")
        b = _bsdf(m)
        b.inputs["Base Color"].default_value = lin(color)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        if emit:
            b.inputs["Emission Color"].default_value = lin(color)
            b.inputs["Emission Strength"].default_value = emit
        if alpha < 1:
            b.inputs["Alpha"].default_value = alpha
            try:
                m.surface_render_method = "BLENDED"
            except AttributeError:
                pass
        MATS[key] = m
    return MATS[key]


def metal(color="#c9ced6"):
    return mat(color, 0.25, 1.0)


def glow(color, strength=2.0):
    return mat(color, emit=strength)


def glass(color="#bfe3ff"):
    return mat(color, 0.05, 0.0, alpha=0.35)


def tex(kind, c1, c2, scale=8.0, rough=0.7):
    """Matière procédurale : noise (crépi, herbe, sable…), bands_x / bands_z (rayures, parquet), checker (carrelage)."""
    key = (kind, c1, c2, scale)
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(f"t{len(MATS)}")
    b = _bsdf(m)
    b.inputs["Roughness"].default_value = rough
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if kind == "checker":
        t = nt.nodes.new("ShaderNodeTexChecker")
        t.inputs["Scale"].default_value = scale
        t.inputs["Color1"].default_value = lin(c1)
        t.inputs["Color2"].default_value = lin(c2)
        nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        MATS[key] = m
        return m
    if kind == "noise":
        t = nt.nodes.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = scale
        t.inputs["Detail"].default_value = 8.0
    else:
        t = nt.nodes.new("ShaderNodeTexWave")
        t.wave_type = "BANDS"
        t.bands_direction = "X" if kind == "bands_x" else "Z"
        t.inputs["Scale"].default_value = scale
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = lin(c1)
    ramp.color_ramp.elements[1].color = lin(c2)
    if kind == "noise":
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.42, 0.62
    else:
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[1].position = 0.5
    nt.links.new(tc.outputs["Object"], t.inputs["Vector"])
    nt.links.new(t.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    MATS[key] = m
    return m


# ---------------------------------------------------------------- formes
def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    COL.objects.link(ob)
    ob.parent, ob.location, ob.rotation_euler = parent, loc, rot
    return ob


def _obj(name, bm, material, parent, loc, rot, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    ob.parent, ob.location, ob.rotation_euler = parent, loc, rot
    return ob


def _m(color, m):
    if m is not None:
        return m
    return mat(color or "#cccccc")


def box(size, loc=(0, 0, 0), color="#cccccc", parent=None, bevel=0.0, rot=(0, 0, 0), m=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    ob = _obj("box", bm, _m(color, m), parent, loc, rot, smooth=False)
    if bevel:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = min(bevel, min(size) * 0.49), 4, "NONE"
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def block(size, loc=(0, 0, 0), color="#cccccc", parent=None, bevel=0.0, rot=(0, 0, 0), m=None):
    """Boîte posée : `loc` est le centre de sa base (z = bas de la boîte)."""
    return box(size, (loc[0], loc[1], loc[2] + size[2] / 2), color, parent, bevel, rot, m)


def sphere(r, loc=(0, 0, 0), color="#cccccc", parent=None, scale=(1, 1, 1), rot=(0, 0, 0), m=None, seg=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(seg // 2, 4), radius=r)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    return _obj("sph", bm, _m(color, m), parent, loc, rot)


def cyl(r, h, loc=(0, 0, 0), color="#cccccc", parent=None, rot=(0, 0, 0), r2=None, m=None, seg=32):
    """Cylindre (ou cône avec r2) centré sur `loc`, axe Z."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    return _obj("cyl", bm, _m(color, m), parent, loc, rot, smooth=seg > 8)


def post(r, h, loc=(0, 0, 0), color="#cccccc", parent=None, r2=None, m=None, seg=32):
    """Cylindre posé : `loc` est le centre de sa base."""
    return cyl(r, h, (loc[0], loc[1], loc[2] + h / 2), color, parent, r2=r2, m=m, seg=seg)


def bar(p0, p1, r, color="#cccccc", parent=None, m=None, seg=16):
    """Tube entre deux points."""
    a, b = Vector(p0), Vector(p1)
    d = b - a
    ob = cyl(r, d.length, (a + b) / 2, color, parent, m=m, seg=seg)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return ob


def capsule(r, length, color="#cccccc", parent=None, loc=(0, 0, 0), rot=(0, 0, 0), m=None):
    """Capsule pendante : origine au centre de la calotte du haut, descend de `length` le long de -Z."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r)
    for v in bm.verts:
        if v.co.z < -1e-6:
            v.co.z -= length
    return _obj("cap", bm, _m(color, m), parent, loc, rot)


def torus(R, r, loc=(0, 0, 0), color="#cccccc", parent=None, rot=(0, 0, 0), m=None, arc=1.0):
    bm = bmesh.new()
    M, N = 40, 12
    steps = M if arc >= 1 else M + 1
    vs = [[bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
           for b in (2 * PI * j / N for j in range(N))] for a in (2 * PI * arc * i / M for i in range(steps))]
    for i in range(M):
        i2 = (i + 1) % M if arc >= 1 else i + 1
        for j in range(N):
            bm.faces.new((vs[i][j], vs[i2][j], vs[i2][(j + 1) % N], vs[i][(j + 1) % N]))
    return _obj("tor", bm, _m(color, m), parent, loc, rot)


def shell(R, loc, color, parent, scale=(1, 1, 1), keep=lambda co: True, thick=0.012):
    """Calotte (cheveux, casquette, dôme) : sphère dont on ne garde que les sommets voulus."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=R)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co / R)], context="VERTS")
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2]))
    ob = _obj("shell", bm, mat(color), parent, loc, (0, 0, 0))
    sol = ob.modifiers.new("solid", "SOLIDIFY")
    sol.thickness = thick
    return ob


def prism(w, d, h, loc=(0, 0, 0), color="#cccccc", parent=None, rot=(0, 0, 0), m=None):
    """Prisme triangulaire (toit), base en z = 0, faîte en z = h, axe X."""
    bm = bmesh.new()
    pts = [(-w / 2, -d / 2, 0), (-w / 2, d / 2, 0), (-w / 2, 0, h), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (w / 2, 0, h)]
    v = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)):
        bm.faces.new([v[i] for i in f])
    return _obj("prism", bm, _m(color, m), parent, loc, rot, smooth=False)


def text(body, size, loc=(0, 0, 0), color="#ffffff", parent=None, rot=(PI / 2, 0, 0), extrude=0.004, emit=0.0):
    """Texte en relief, lisible depuis -Y (face caméra par défaut)."""
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body, cu.size, cu.extrude = str(body), size, extrude
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    if FONT:
        cu.font = FONT
    ob = bpy.data.objects.new("txt", cu)
    COL.objects.link(ob)
    ob.data.materials.append(mat(color, emit=emit))
    ob.parent, ob.location, ob.rotation_euler = parent, loc, rot
    return ob


def lamp(kind, energy, loc, color="#fff4e0", parent=None, size=0.3, rot=(0, 0, 0)):
    ld = bpy.data.lights.new("lamp", kind)
    ld.energy = energy
    ld.color = lin(color)[:3]
    if kind == "AREA":
        ld.size = size
    elif kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    ob = bpy.data.objects.new("lamp", ld)
    COL.objects.link(ob)
    ob.parent, ob.location, ob.rotation_euler = parent, loc, rot
    return ob


# ---------------------------------------------------------------- animation
def kf(ob, prop, idx, f, v):
    getattr(ob, prop)[idx] = v
    ob.keyframe_insert(prop, index=idx, frame=f)
    STATE[(ob.name, prop, idx)] = v


def cur(ob, prop, idx):
    return STATE.get((ob.name, prop, idx), getattr(ob, prop)[idx])


def move(ob, prop, idx, f0, f1, v):
    """Passe de la valeur courante (tenue jusqu'à f0) à v en f1."""
    kf(ob, prop, idx, f0, cur(ob, prop, idx))
    kf(ob, prop, idx, max(f1, f0 + 1), v)


def wiggle(ob, prop, idx, f0, f1, amp, period, fps, base=None, step=None):
    """Oscillation sinusoïdale autour de `base` entre f0 et f1, puis retour à `base`."""
    base = cur(ob, prop, idx) if base is None else base
    step = step or max(2, int(period * fps / 4))
    f = f0
    while f < f1:
        kf(ob, prop, idx, f, base + amp * math.sin(2 * PI * (f - f0) / (period * fps)))
        f += step
    kf(ob, prop, idx, f1, base)
