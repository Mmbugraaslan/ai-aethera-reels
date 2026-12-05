"""
PRO_REAL scene: a Sarajevo shopfront on a rainy night, one module, six variants.

    python run_pipeline.py --scene sarajevo_shop --cfg '{"variant":"kafic"}' --out r --preview

Variants: kafic · berbernica · klinika · cevabdzinica · pekara · aethera
Everything is procedural (0 downloaded models, 0 image textures). Sign letters
are Blender text objects set in the OFL fonts that ship with the skill.

Layout: shop facade front plane at y = 0 (building extends to +Y), sidewalk
y in [-2.3, 0], cobbled street y < -2.3. Camera stands in the street looking
up at the facade at a slight 3/4 angle.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

import pro_real_lib as L
from pro_real_lib import hex_lin, kelvin_rgb

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "..", "..", "assets", "fonts")

SIDEWALK = -2.3
CURB_H = 0.14

DEFAULTS = dict(variant="kafic", lamp_power=2600.0, lamp_fill=220.0,
                fog_density=0.008, rain_count=2600, splash_count=130)


def _lin(h):
    return hex_lin(h)


# ---------------------------------------------------------------------------
# variant table: what makes each shop its own
# ---------------------------------------------------------------------------

VARIANTS = {
    "kafic": dict(
        facade=dict(kind="paint", color="#b4a184", toy="#f2c879"),
        upper=dict(kind="paint", color="#a99a82", toy="#f6dca0"),
        sign_band="#1f2a22", sign="KAFA", sign_sub="SARAJEVO · OD 1984",
        neon="#ff9a45", interior_k=2800, interior_power=420, awning="#244a35",
        awning_toy="#2fbf71", props="cafe", left="#7e5f4a", right="#c9c0ae",
        camera=dict(loc=(-2.18, -9.4, 1.6), at=(0.4, 0.0, 3.9)),
    ),
    "berbernica": dict(
        facade=dict(kind="brick", color="#5e3226", toy="#d4553a"),
        upper=dict(kind="paint", color="#8c8a85", toy="#cfd6de"),
        sign_band="#101215", sign="BERBER", sign_sub="ŠIŠANJE · BRIJANJE",
        neon="#7fd3ff", interior_k=5200, interior_power=380, awning=None,
        props="barber", left="#b9aa8c", right="#6d6a63",
        camera=dict(loc=(2.07, -9.4, 1.6), at=(-0.3, 0.0, 3.9)),
    ),
    "klinika": dict(
        facade=dict(kind="paint", color="#d2cfc7", toy="#f4f4f4"),
        upper=dict(kind="paint", color="#c4c0b6", toy="#e9e6dd"),
        sign_band="#e9ebe8", sign="DENTAL", sign_sub="STOMATOLOŠKA ORDINACIJA",
        neon="#29d17d", sign_text_color="#0f6b3f", interior_k=6200,
        interior_power=520, awning=None, props="clinic", left="#9c8f7c", right="#7b8794",
        camera=dict(loc=(-1.84, -9.4, 1.6), at=(0.5, 0.0, 3.9)),
    ),
    "cevabdzinica": dict(
        facade=dict(kind="wood", color="#5b3f28", toy="#c8823e"),
        upper=dict(kind="paint", color="#d6cbb4", toy="#fff1cf"),
        sign_band="#2a1a10", sign="ĆEVABI", sign_sub="BAŠČARŠIJA",
        neon="#ffb347", interior_k=2400, interior_power=460, awning="roof",
        props="cevap", left="#e0d6c0", right="#8a6a4c",
        camera=dict(loc=(1.95, -9.4, 1.6), at=(-0.4, 0.0, 3.9)),
    ),
    "pekara": dict(
        facade=dict(kind="paint", color="#6f8fa3", toy="#6fc3f0"),
        upper=dict(kind="paint", color="#cfc3a8", toy="#ffe9b0"),
        sign_band="#f1ead8", sign="PEKARA", sign_sub="SVJEŽE SVAKO JUTRO",
        neon="#ffd34d", sign_text_color="#7a4a12", interior_k=3200,
        interior_power=440, awning="#8a2f24", awning_toy="#ff5a4a", props="bakery",
        left="#a8977a", right="#d7cdb8",
        camera=dict(loc=(-2.07, -9.4, 1.6), at=(0.4, 0.0, 3.9)),
    ),
    "aethera": dict(
        facade=dict(kind="paint", color="#1d1f24", toy="#3a3f4a"),
        upper=dict(kind="concrete", color="#5c5d60", toy="#a7adb8"),
        sign_band="#0b0c0f", sign="Æ AETHERA", sign_sub="AI STUDIO · WEB · APPS · VIDEO",
        neon="#7ee7ff", interior_k=None, interior_rgb="#5a6dff", interior_power=520,
        awning=None, props="studio", left="#8f8577", right="#b3aa9a",
        camera=dict(loc=(1.84, -9.4, 1.6), at=(-0.3, 0.0, 3.9)),
    ),
}


# ---------------------------------------------------------------------------
# extra texture recipe: wet Sarajevo cobblestones (kaldrma)
# ---------------------------------------------------------------------------

def tex_cobble(nb, spec, stage):
    base = spec["color"]
    sc = spec.get("stone_scale", 6.5)
    vec = nb.scaled_pos((1.0, 1.25, 1.0))
    cells = nb.voronoi(vec, scale=sc, randomness=0.8)
    edges = nb.voronoi(vec, scale=sc, feature="DISTANCE_TO_EDGE", randomness=0.8)
    sep = nb.new("ShaderNodeSeparateColor")
    nb.l.new(cells.outputs["Color"], sep.inputs[0])
    r = sep.outputs[0]
    col = nb.ramp(r, [(0.0, (base[0] * 0.55, base[1] * 0.55, base[2] * 0.58, 1)),
                      (0.5, base),
                      (1.0, (base[0] * 1.45, base[1] * 1.35, base[2] * 1.2, 1))])
    joint = nb.map_range(edges.outputs["Distance"], 0.0, 0.07, 1.0, 0.0, "SMOOTHSTEP")
    col = nb.mix(joint, col, (0.03, 0.028, 0.025, 1))
    col, gf = L._grime(nb, col, scale=0.8, amount=0.45, dark=0.4)
    dome = nb.map_range(edges.outputs["Distance"], 0.0, 0.22, 0.0, 1.0, "SMOOTHSTEP")
    fine = nb.noise(scale=55, detail=5, roughness=0.7).outputs["Fac"]
    h = nb.math("ADD", nb.math("MULTIPLY", dome, 0.8), nb.math("MULTIPLY", fine, 0.15))
    rough = nb.map_range(fine, 0.3, 0.7, 0.7, 0.9)
    return col, h, rough, None


def tex_pole(nb, spec, stage):
    """Barber pole: diagonal red / white / blue bands on the cylinder."""
    w = nb.wave(nb.scaled_pos((1, 1, 1)), scale=spec.get("band_scale", 2.2), distortion=0.0,
                detail=0.0, wave_type="BANDS", direction="DIAGONAL")
    col = nb.ramp(w.outputs["Fac"], [(0.0, _lin("#c8102e")), (0.33, _lin("#c8102e")),
                                     (0.34, _lin("#f2f2f2")), (0.66, _lin("#f2f2f2")),
                                     (0.67, _lin("#1d4fa0")), (1.0, _lin("#1d4fa0"))],
                  interp="CONSTANT")
    return col, None, 0.15, {"emission_color": col}


L.TEXTURE_RECIPES["cobble"] = tex_cobble
L.TEXTURE_RECIPES["pole"] = tex_pole


# ---------------------------------------------------------------------------
# materials
# ---------------------------------------------------------------------------

def specs(cfg, V):
    neon = (*_lin(V["neon"])[:3], 1.0)
    if V.get("interior_k"):
        inner = (*kelvin_rgb(V["interior_k"]), 1.0)
    else:
        inner = (*_lin(V["interior_rgb"])[:3], 1.0)
    f, u = V["facade"], V["upper"]
    s = {
        "street": dict(name="street", kind="cobble", color=_lin("#5a5650"), toy=_lin("#9aa3ad"),
                       wet=0.75, puddles=True, puddle_amount=0.52, puddle_scale=0.45, bump=0.5),
        "sidewalk": dict(name="sidewalk", kind="concrete", color=_lin("#77736c"),
                         toy=_lin("#c9c9c9"), rough=0.8, wet=0.65, grime=0.45, puddles=True,
                         puddle_amount=0.54, puddle_scale=0.9),
        "curb": dict(name="curb", kind="concrete", color=_lin("#8c877e"), toy=_lin("#e0e0e0"),
                     rough=0.75, wet=0.5, grime=0.5),
        "facade": dict(name="facade", kind=f["kind"], color=_lin(f["color"]), toy=_lin(f["toy"]),
                       axes="XZ", rough=0.8, wet=0.45, bump=0.4, grime=0.35,
                       under=_lin("#8a8378")),
        "upper": dict(name="upper", kind=u["kind"], color=_lin(u["color"]), toy=_lin(u["toy"]),
                      axes="XZ", rough=0.85, wet=0.35, grime=0.45, under=_lin("#7d766b")),
        "left": dict(name="left_bldg", kind="paint", color=_lin(V["left"]), toy=_lin("#e9d9a8"),
                     rough=0.85, wet=0.35, grime=0.5, under=_lin("#6f685d")),
        "right": dict(name="right_bldg", kind="paint", color=_lin(V["right"]),
                      toy=_lin("#d9b8e8"), rough=0.85, wet=0.35, grime=0.5,
                      under=_lin("#6f685d")),
        "trim": dict(name="trim", kind="concrete", color=_lin("#b5ae9f"), toy=_lin("#ffffff"),
                     rough=0.8, wet=0.35, grime=0.55),
        "roof": dict(name="roof", kind="brick", color=_lin("#6b2f22"), toy=_lin("#c0392b"),
                     axes="XY", wet=0.6, bump=0.5, mortar=_lin("#3a2a22")),
        "frame": dict(name="frame", kind="metal", color=_lin("#17181a"), toy=_lin("#2b2f36"),
                      metal=0.7, rough=0.4, rust=0.15, wet=0.45),
        "sign_band": dict(name="sign_band", kind="paint", color=_lin(V["sign_band"]),
                          toy=_lin(V["sign_band"]), rough=0.45, wet=0.4,
                          under=_lin("#4a4a4a")),
        "neon": dict(name="neon", kind="emissive",
                     color=_lin(V.get("sign_text_color", V["neon"])), toy=_lin(V["neon"]),
                     rough=0.3, emission=(neon, 9.0)),
        "neon_sub": dict(name="neon_sub", kind="emissive", color=_lin("#e8e4da"),
                         toy=_lin("#ffffff"), rough=0.4,
                         emission=((*kelvin_rgb(4200), 1.0), 2.5)),
        "shop_glass": dict(name="shop_glass", kind="glass", color=_lin("#1d232b"),
                           toy=_lin("#5aa2ea"), rough=0.04, emission=(inner, 0.32),
                           day_curtain=_lin("#a28b6a")),
        "glass": dict(name="glass", kind="glass", color=_lin("#20262e"), toy=_lin("#5aa2ea"),
                      rough=0.05),
        "glass_warm": dict(name="glass_warm", kind="glass", color=_lin("#232a33"),
                           toy=_lin("#5aa2ea"), rough=0.05,
                           emission=((*kelvin_rgb(3000), 1.0), 1.1),
                           day_curtain=_lin("#b88b4a")),
        "shutter": dict(name="shutter", kind="paint", color=_lin("#4b3a2a"), toy=_lin("#a0612b"),
                        rough=0.6, wet=0.3, under=_lin("#2f2a24")),
        "bulb": dict(name="bulb", kind="bulb", color=(0.9, 0.9, 0.85, 1), toy=_lin("#fff3c4"),
                     emission=((*kelvin_rgb(2600), 1.0), 70.0)),
        "lamp_glass": dict(name="lamp_glass", kind="emissive", color=_lin("#d9cfae"),
                           toy=_lin("#fff3c4"), rough=0.2,
                           emission=((*kelvin_rgb(2600), 1.0), 9.0)),
        "iron": dict(name="iron", kind="metal", color=_lin("#141516"), toy=_lin("#2f3b33"),
                     metal=0.75, rough=0.45, rust=0.35, wet=0.5),
        "wood": dict(name="wood", kind="wood", color=_lin("#6a4b31"), toy=_lin("#d08c3c"),
                     rough=0.8, wet=0.45, bump=0.3),
        "plant": dict(name="plant", kind="plain", color=_lin("#2f4a22"), toy=_lin("#3fbf4a"),
                      rough=0.7, wet=0.6, grime=0.3),
        "pot": dict(name="pot", kind="concrete", color=_lin("#5d5a55"), toy=_lin("#a0a0a0"),
                    rough=0.8, wet=0.5, grime=0.5),
        "bin": dict(name="bin", kind="metal", color=_lin("#24432f"), toy=_lin("#2fa36b"),
                    metal=0.4, rough=0.5, rust=0.3, wet=0.5),
        "awning": dict(name="awning", kind="paint",
                       color=_lin(V["awning"] if V["awning"] and V["awning"] != "roof"
                                  else "#333333"),
                       toy=_lin(V.get("awning_toy", "#2fbf71")), rough=0.75, wet=0.6,
                       under=_lin("#d8d0bf")),
        "cloth": dict(name="cloth", kind="plain", color=_lin("#e9e4d8"), toy=_lin("#ffffff"),
                      rough=0.85, wet=0.4, grime=0.2),
        "bread": dict(name="bread", kind="plain", color=_lin("#9b5a24"), toy=_lin("#f0a24a"),
                      rough=0.75, grime=0.35, grime_scale=6.0),
        "pole": dict(name="pole", kind="pole", color=_lin("#cccccc"), toy=_lin("#e84a4a"),
                     emission=((1, 1, 1, 1), 1.8)),
        "led": dict(name="led", kind="emissive", color=_lin("#9fb7ff"), toy=_lin("#7ee7ff"),
                    rough=0.3, emission=(neon, 6.0)),
        "cross": dict(name="cross", kind="emissive", color=_lin("#1f9d5c"), toy=_lin("#29d17d"),
                      rough=0.3, emission=(neon, 8.0)),
        "leaf": dict(name="leaf", kind="leaf", color=_lin("#9b4a12"), toy=_lin("#ffb03a"),
                     wet=0.6),
        "stone": dict(name="stone", kind="plain", color=_lin("#8a847c"), toy=_lin("#9a9a9a"),
                      rough=0.5, wet=0.3, grime=0.2),
    }
    return s


class Mats:
    def __init__(self, stage, cfg, V):
        self.stage, self.s, self.cache = stage, specs(cfg, V), {}

    def __call__(self, key):
        if key not in self.cache:
            spec = dict(self.s[key])
            if spec.get("puddles"):
                self.cache[key] = L.make_ground_material(spec, self.stage)
            else:
                self.cache[key] = L.make_material(spec, self.stage)
        return self.cache[key]


def _m(ob, mat):
    if hasattr(ob.data, "materials"):
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    return ob


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def text_obj(name, body, size, loc, mat, col, font="LilitaOne-Regular.ttf", extrude=0.035,
             align="CENTER", bevel=0.004):
    if any(ord(c) > 255 for c in body):
        font = "Baloo2-Variable.ttf"
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.align_x = align
    cu.align_y = "CENTER"
    path = os.path.join(FONT_DIR, font)
    if os.path.exists(path):
        cu.font = bpy.data.fonts.load(path, check_existing=True)
    ob = bpy.data.objects.new(name, cu)
    L.link(ob, col)
    ob.location = loc
    ob.rotation_euler = (math.radians(90), 0, 0)   # stand up, face -Y
    cu.materials.append(mat)
    return ob


def front_window(name, x, z, w, h, key, M, col, y0=0.0, recess=-0.015, sill=True):
    g = L.plane(f"{name}_glass", (w, h), (x, y0 + recess, z), rotation_deg=(90, 0, 0), col=col)
    _m(g, M(key))
    bm = bmesh.new()
    t = 0.07
    fy = y0 + recess - 0.03 if recess > 0 else y0 - 0.04
    L.bm_box(bm, (w + 2 * t, 0.08, t), (x, fy, z + h / 2 + t / 2))
    L.bm_box(bm, (w + 2 * t, 0.08, t), (x, fy, z - h / 2 - t / 2))
    L.bm_box(bm, (t, 0.08, h), (x - w / 2 - t / 2, fy, z))
    L.bm_box(bm, (t, 0.08, h), (x + w / 2 + t / 2, fy, z))
    L.bm_box(bm, (0.045, 0.06, h), (x, fy, z))
    L.bm_box(bm, (w, 0.06, 0.04), (x, fy, z + h * 0.2))
    _m(L._obj_from_bm(bm, f"{name}_frame", col), M("frame" if key == "shop_glass" else "trim"))
    if recess <= 0:
        fy = None
    # reveal (side jambs of the recess)
    bm = bmesh.new()
    if recess <= 0:
        L.bm_box(bm, (w + 0.24, 0.05, 0.05), (x, y0 - 0.02, z + h / 2 + 0.1))
    else:
        L.bm_box(bm, (0.04, recess, h + 0.14), (x - w / 2 - 0.09, y0 + recess / 2, z))
        L.bm_box(bm, (0.04, recess, h + 0.14), (x + w / 2 + 0.09, y0 + recess / 2, z))
        L.bm_box(bm, (w + 0.22, recess, 0.04), (x, y0 + recess / 2, z + h / 2 + 0.09))
    _m(L._obj_from_bm(bm, f"{name}_reveal", col), M("trim"))
    if sill:
        bm = bmesh.new()
        L.bm_box(bm, (w + 0.3, 0.2, 0.07), (x, y0 - 0.06, z - h / 2 - 0.1))
        L.bm_box(bm, (w + 0.34, 0.08, 0.2), (x, y0 - 0.03, z + h / 2 + 0.17))
        _m(L._obj_from_bm(bm, f"{name}_sill", col), M("trim"))


def shutters(name, x, z, w, h, M, col):
    """Bosnian wooden window shutters, opened flat against the wall."""
    bm = bmesh.new()
    for side in (-1, 1):
        cx = x + side * (w / 2 + 0.17 + w / 4)
        L.bm_box(bm, (w / 2, 0.04, h), (cx, -0.03, z))
        for k in range(9):
            L.bm_box(bm, (w / 2 - 0.06, 0.02, 0.03), (cx, -0.055, z - h / 2 + 0.12 + k * (h - 0.2) / 8),
                     (20, 0, 0))
    _m(L._obj_from_bm(bm, f"{name}_shutters", col), M("shutter"))


def planter(name, x, y, M, col, rng, r=0.28, h=0.45):
    _m(L.box(f"{name}_pot", (r * 2, r * 2, h), (x, y, h / 2 + 0.0), col=col, bevel=0.02), M("pot"))
    for k in range(3):
        b = L.sphere(f"{name}_bush{k}", r * rng.uniform(0.7, 0.95),
                     (x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1),
                      h + r * 0.55 + k * 0.12), subdiv=3, col=col, scale=(1, 1, 0.9))
        L.displace(b, strength=r * 0.35, scale=0.09, seed=k)
        _m(b, M("plant"))


def bistro_set(name, x, y, M, col, rng):
    bm = bmesh.new()
    L.bm_cyl(bm, 0.3, 0.025, (x, y, 0.74), segments=28)
    L.bm_cyl(bm, 0.025, 0.72, (x, y, 0.37), segments=10)
    L.bm_cyl(bm, 0.2, 0.02, (x, y, 0.01), segments=20)
    for ang in (rng.uniform(-30, 30), 180 + rng.uniform(-30, 30)):
        a = math.radians(ang)
        cx, cy = x + math.cos(a) * 0.55, y + math.sin(a) * 0.55
        L.bm_cyl(bm, 0.2, 0.03, (cx, cy, 0.46), segments=20)
        for k in range(4):
            la = a + math.pi / 4 + k * math.pi / 2
            L.bm_cyl(bm, 0.012, 0.46, (cx + math.cos(la) * 0.15, cy + math.sin(la) * 0.15, 0.23),
                     segments=6)
        bx, by = cx + math.cos(a) * 0.18, cy + math.sin(a) * 0.18
        L.bm_box(bm, (0.36, 0.025, 0.32), (bx, by, 0.72), (0, 0, ang + 90))
    _m(L._obj_from_bm(bm, f"{name}_set", col, smooth=True), M("iron"))


def street_lamp(M, col, x=-3.9, y=-1.95):
    """Old Sarajevo cast-iron lantern on a fluted post. Returns bulb position."""
    bm = bmesh.new()
    L.bm_cyl(bm, 0.14, 0.5, (x, y, 0.25), segments=16)
    L.bm_cyl(bm, 0.1, 0.12, (x, y, 0.56), segments=16)
    L.bm_cyl(bm, 0.055, 3.6, (x, y, 2.35), segments=12)
    L.bm_cyl(bm, 0.085, 0.1, (x, y, 4.15), segments=16)
    # lantern cage
    zc = 4.55
    for dx, dy in ((-0.17, -0.17), (0.17, -0.17), (0.17, 0.17), (-0.17, 0.17)):
        L.bm_box(bm, (0.025, 0.025, 0.55), (x + dx, y + dy, zc))
    L.bm_box(bm, (0.44, 0.44, 0.04), (x, y, zc - 0.28))
    L.bm_cyl(bm, 0.32, 0.18, (x, y, zc + 0.36), segments=4, rot_deg=(0, 0, 45))
    L.bm_cyl(bm, 0.04, 0.2, (x, y, zc + 0.55), segments=8)
    _m(L._obj_from_bm(bm, "lamp_post", col, smooth=False), M("iron"))
    glass = L.box("lamp_glass", (0.32, 0.32, 0.5), (x, y, zc), col=col)
    _m(glass, M("lamp_glass"))
    bulb = Vector((x, y, zc - 0.05))
    return bulb


# ---------------------------------------------------------------------------
# structure
# ---------------------------------------------------------------------------

def build_ground(M, col):
    _m(L.plane("street", (40, 26), (0, SIDEWALK - 13, 0), col=col), M("street"))
    _m(L.box("sidewalk", (40, -SIDEWALK, CURB_H), (0, SIDEWALK / 2, CURB_H / 2), col=col),
       M("sidewalk"))
    _m(L.box("curb", (40, 0.22, CURB_H + 0.02), (0, SIDEWALK + 0.11, (CURB_H + 0.02) / 2),
             col=col, bevel=0.015), M("curb"))
    # gutter grate
    bm = bmesh.new()
    gx = 1.2
    for k in range(10):
        L.bm_box(bm, (0.035, 0.36, 0.02), (gx - 0.25 + k * 0.055, SIDEWALK - 0.28, 0.008))
    L.bm_box(bm, (0.6, 0.04, 0.025), (gx, SIDEWALK - 0.1, 0.01))
    L.bm_box(bm, (0.6, 0.04, 0.025), (gx, SIDEWALK - 0.46, 0.01))
    _m(L._obj_from_bm(bm, "grate", col), M("iron"))


def build_buildings(M, col, V, rng):
    # hero building: x in [-5, 5], ground floor shop 0..4.2, two upper floors, eave
    W = 10.0
    # ground floor = facade slab (0.35 deep) with real openings + building body behind
    D = 0.35
    for nm, x0, x1, z0, z1 in (("pier_l", -5.0, -3.73, 0.0, 4.2),
                               ("pier_m", 1.13, 1.98, 0.0, 4.2),
                               ("pier_r", 3.12, 5.0, 0.0, 4.2),
                               ("lintel", -3.73, 3.12, 3.03, 4.2),
                               ("under_win", -3.73, 1.13, 0.0, 0.53),
                               ("over_door", 1.98, 3.12, 2.55, 3.03)):
        _m(L.box(nm, (x1 - x0, D, z1 - z0), ((x0 + x1) / 2, D / 2, (z0 + z1) / 2), col=col),
           M("facade"))
    _m(L.box("hero_body", (W, 5.6, 4.2), (0, D + 0.01 + 2.8, 2.1), col=col), M("frame"))
    _m(L.box("hero_upper", (W, 6, 6.6), (0, 3.0, 4.2 + 3.3), col=col), M("upper"))
    _m(L.box("band_1", (W + 0.1, 0.22, 0.24), (0, -0.08, 4.25), col=col, bevel=0.01), M("trim"))
    _m(L.box("band_2", (W + 0.1, 0.14, 0.14), (0, -0.05, 7.5), col=col, bevel=0.01), M("trim"))
    _m(L.box("cornice", (W + 0.5, 0.6, 0.35), (0, -0.2, 10.95), col=col, bevel=0.02), M("trim"))
    # pitched roof (sloped slab toward the street)
    _m(L.box("roof", (W + 0.8, 3.6, 0.18), (0, 1.15, 11.55), (-22, 0, 0), col=col), M("roof"))
    # upper windows (2 floors x 4) + shutters, some lit
    lit = {(0, 1), (2, 0), (3, 1)}
    for ci, x in enumerate((-3.6, -1.2, 1.2, 3.6)):
        for ri, z in enumerate((5.85, 9.0)):
            key = "glass_warm" if (ci, ri) in lit else "glass"
            front_window(f"up{ci}{ri}", x, z, 1.05, 1.6, key, M, col)
            if V["props"] in ("cevap", "cafe", "bakery") and (ci + ri) % 2 == 0:
                shutters(f"up{ci}{ri}", x, z, 1.05, 1.6, M, col)
    # small balcony on floor 2 (cafe / barber / bakery)
    if V["props"] in ("cafe", "barber", "bakery", "studio"):
        bm = bmesh.new()
        bx = 1.2
        L.bm_box(bm, (1.9, 0.7, 0.1), (bx, -0.35, 4.95))
        for k in range(17):
            L.bm_box(bm, (0.018, 0.018, 0.95), (bx - 0.92 + k * 0.115, -0.68, 5.45))
        L.bm_box(bm, (1.9, 0.04, 0.04), (bx, -0.68, 5.93))
        L.bm_box(bm, (0.04, 0.7, 0.04), (bx - 0.95, -0.35, 5.93))
        L.bm_box(bm, (0.04, 0.7, 0.04), (bx + 0.95, -0.35, 5.93))
        _m(L._obj_from_bm(bm, "balcony", col), M("iron"))

    # neighbours: left (taller, set back) and right (lower)
    _m(L.box("left_bldg", (8, 6, 13.5), (-9.0, 3.4, 6.75), col=col), M("left"))
    _m(L.box("right_bldg", (8, 6, 9.4), (9.0, 2.8, 4.7), col=col), M("right"))
    _m(L.box("left_cornice", (8.3, 0.5, 0.3), (-9.0, 0.3, 13.4), col=col), M("trim"))
    _m(L.box("right_cornice", (8.3, 0.5, 0.3), (9.0, -0.3, 9.3), col=col), M("trim"))
    for ci, x in enumerate((-11.0, -8.6, -6.3)):
        for ri, z in enumerate((2.0, 5.4, 8.6, 11.6)):
            key = "glass_warm" if (ci * 3 + ri) % 5 == 1 else "glass"
            front_window(f"L{ci}{ri}", x, z, 1.0, 1.5, key, M, col, y0=0.4)
    for ci, x in enumerate((6.4, 8.8, 11.2)):
        for ri, z in enumerate((2.0, 5.2, 8.0)):
            key = "glass_warm" if (ci + ri) % 4 == 2 else "glass"
            front_window(f"R{ci}{ri}", x, z, 1.0, 1.45, key, M, col, y0=-0.2)
    # a far building at the end of the street (left, behind) for depth
    _m(L.box("far_bldg", (10, 6, 15), (-17.0, 9.0, 7.5), col=col), M("upper"))


def build_shopfront(M, col, V, rng):
    # recessed shop window + door, sign band with letters
    _m(L.box("plinth", (6.2, 0.12, 0.45), (-1.15, -0.05, 0.22), col=col, bevel=0.01), M("trim"))
    _m(L.box("plinth_r", (1.85, 0.12, 0.45), (4.05, -0.05, 0.22), col=col, bevel=0.01), M("trim"))
    front_window("shopwin", -1.3, 1.75, 4.6, 2.3, "shop_glass", M, col, recess=0.35, sill=False)
    # glass door
    g = L.plane("door_glass", (1.05, 2.3), (2.55, 0.35, 1.3), rotation_deg=(90, 0, 0), col=col)
    _m(g, M("shop_glass"))
    bm = bmesh.new()
    for dx in (-0.57, 0.57):
        L.bm_box(bm, (0.08, 0.1, 2.5), (2.55 + dx, 0.31, 1.25))
    L.bm_box(bm, (1.22, 0.1, 0.1), (2.55, 0.31, 2.5))
    L.bm_box(bm, (1.05, 0.06, 0.1), (2.55, 0.3, 0.15))
    L.bm_box(bm, (0.03, 0.05, 0.5), (2.2, 0.27, 1.15))       # handle
    _m(L._obj_from_bm(bm, "door_frame", col), M("frame"))
    bm = bmesh.new()
    L.bm_box(bm, (0.04, 0.35, 2.6), (1.96, 0.175, 1.3))
    L.bm_box(bm, (0.04, 0.35, 2.6), (3.14, 0.175, 1.3))
    _m(L._obj_from_bm(bm, "door_reveal", col), M("trim"))
    _m(L.box("door_step", (1.4, 0.4, 0.12), (2.55, -0.15, 0.06), col=col, bevel=0.01), M("curb"))

    # pendant lamps inside the window recess
    bm = bmesh.new()
    for x in (-3.0, -1.3, 0.4):
        L.bm_cyl(bm, 0.004, 0.55, (x, 0.24, 2.7), segments=6)
    _m(L._obj_from_bm(bm, "pendant_cords", col), M("frame"))
    for i, x in enumerate((-3.0, -1.3, 0.4)):
        sh = L.cylinder(f"pendant{i}", 0.05, 0.14, (x, 0.24, 2.38), radius2=0.17, col=col,
                        cap=False, segments=24)
        sh.rotation_euler = (math.pi, 0, 0)
        _m(sh, M("frame"))
        _m(L.sphere(f"pendant_bulb{i}", 0.045, (x, 0.24, 2.33), col=col), M("bulb"))

    # sign band
    _m(L.box("sign_band", (8.2, 0.16, 0.95), (0, -0.1, 3.55), col=col, bevel=0.01), M("sign_band"))
    sz = 0.62 if len(V["sign"]) <= 7 else 0.52
    text_obj("sign", V["sign"], sz, (0, -0.2, 3.62), M("neon"), col)
    text_obj("sign_sub", V["sign_sub"], 0.15, (0, -0.2, 3.2), M("neon_sub"), col,
             extrude=0.01, bevel=0.0)


def build_variant_props(M, col, V, rng):
    p = V["props"]
    if V["awning"] and V["awning"] != "roof":
        # folded-out canvas awning over the window with a valance
        aw = L.box("awning", (5.2, 1.7, 0.04), (-1.3, -0.75, 2.6), (-28, 0, 0), col=col)
        _m(aw, M("awning"))
        _m(L.box("awning_val", (5.2, 0.03, 0.22), (-1.3, -1.5, 2.1), col=col), M("awning"))
        bm = bmesh.new()
        for dx in (-2.55, 2.55):
            L.bm_beam(bm, (-1.3 + dx, 0.0, 2.25), (-1.3 + dx, -1.45, 2.25), 0.025)
        _m(L._obj_from_bm(bm, "awning_arms", col), M("iron"))
    if V["awning"] == "roof":
        # Baščaršija style tiled canopy on timber brackets
        _m(L.box("canopy", (8.6, 1.5, 0.14), (0, -0.65, 4.0), (-18, 0, 0), col=col), M("roof"))
        bm = bmesh.new()
        for x in (-3.9, -1.3, 1.3, 3.9):
            L.bm_beam(bm, (x, 0.0, 3.1), (x, -1.25, 3.85), 0.09)
        _m(L._obj_from_bm(bm, "brackets", col), M("wood"))

    if p == "cafe":
        bistro_set("t1", -2.6, -1.25, M, col, rng)
        bistro_set("t2", 0.0, -1.3, M, col, rng)
        planter("pl1", 4.1, -0.45, M, col, rng)
        planter("pl2", -4.4, -0.45, M, col, rng)
    elif p == "barber":
        pole = L.cylinder("barber_pole", 0.1, 1.1, (1.65, -0.22, 2.0), segments=32, col=col)
        _m(pole, M("pole"))
        bm = bmesh.new()
        L.bm_cyl(bm, 0.13, 0.12, (1.65, -0.22, 2.6), segments=24)
        L.bm_cyl(bm, 0.13, 0.12, (1.65, -0.22, 1.4), segments=24)
        L.bm_box(bm, (0.05, 0.22, 0.05), (1.65, -0.1, 2.6))
        L.bm_box(bm, (0.05, 0.22, 0.05), (1.65, -0.1, 1.4))
        _m(L._obj_from_bm(bm, "pole_caps", col, smooth=True), M("frame"))
        # wooden bench under the window
        bm = bmesh.new()
        for k in range(3):
            L.bm_box(bm, (2.0, 0.11, 0.035), (-1.3, -0.5 + k * 0.13, 0.46))
        L.bm_box(bm, (2.0, 0.035, 0.3), (-1.3, -0.2, 0.75), (-12, 0, 0))
        _m(L._obj_from_bm(bm, "bench", col), M("wood"))
        bm = bmesh.new()
        for x in (-2.15, -0.45):
            L.bm_box(bm, (0.05, 0.42, 0.45), (x, -0.4, 0.23))
        _m(L._obj_from_bm(bm, "bench_legs", col), M("iron"))
        planter("pl1", 4.1, -0.45, M, col, rng)
    elif p == "clinic":
        # protruding green cross on a bracket + steps with rail
        bm = bmesh.new()
        L.bm_box(bm, (0.04, 0.5, 0.04), (3.6, -0.25, 3.0))
        _m(L._obj_from_bm(bm, "cross_arm", col), M("frame"))
        bm = bmesh.new()
        L.bm_box(bm, (0.08, 0.2, 0.6), (3.6, -0.55, 3.0))
        L.bm_box(bm, (0.08, 0.6, 0.2), (3.6, -0.55, 3.0))
        _m(L._obj_from_bm(bm, "cross", col), M("cross"))
        bm = bmesh.new()
        L.bm_box(bm, (1.8, 0.45, 0.12), (2.55, -0.5, 0.06))
        _m(L._obj_from_bm(bm, "step2", col), M("curb"))
        bm = bmesh.new()
        L.bm_cyl(bm, 0.02, 0.95, (1.75, -0.65, 0.5), segments=8)
        L.bm_cyl(bm, 0.02, 0.95, (1.75, -0.05, 0.6), segments=8)
        L.bm_beam(bm, (1.75, -0.7, 0.96), (1.75, 0.0, 1.06), 0.03)
        _m(L._obj_from_bm(bm, "rail", col), M("iron"))
        planter("pl1", 4.3, -0.45, M, col, rng, r=0.32, h=0.6)
        planter("pl2", -4.3, -0.45, M, col, rng, r=0.32, h=0.6)
    elif p == "cevap":
        # low wooden tables + stools (sofra style) and a grill hood vent
        for i, x in enumerate((-2.8, -0.6)):
            bm = bmesh.new()
            L.bm_box(bm, (0.8, 0.6, 0.04), (x, -1.2, 0.62))
            for dx, dy in ((-0.35, -0.25), (0.35, -0.25), (0.35, 0.25), (-0.35, 0.25)):
                L.bm_box(bm, (0.05, 0.05, 0.6), (x + dx, -1.2 + dy, 0.3))
            for sx in (-0.55, 0.55):
                L.bm_cyl(bm, 0.17, 0.04, (x + sx, -1.25, 0.42), segments=16)
                L.bm_cyl(bm, 0.02, 0.4, (x + sx, -1.25, 0.2), segments=6)
            _m(L._obj_from_bm(bm, f"sofra{i}", col), M("wood"))
            cloth = L.box(f"cloth{i}", (0.84, 0.64, 0.01), (x, -1.2, 0.645), col=col)
            _m(cloth, M("cloth"))
        _m(L.box("vent", (0.5, 0.5, 2.4), (4.4, 0.25, 5.4), col=col, bevel=0.01), M("frame"))
    elif p == "bakery":
        # display shelves with loaves just behind the facade line, inside the recess
        bm = bmesh.new()
        for z in (1.05, 1.65):
            L.bm_box(bm, (4.4, 0.28, 0.03), (-1.3, 0.18, z))
        _m(L._obj_from_bm(bm, "shelves", col), M("wood"))
        for k in range(16):
            z = 1.05 if k < 8 else 1.65
            x = -3.3 + (k % 8) * 0.55 + rng.uniform(-0.05, 0.05)
            b = L.sphere(f"loaf{k}", 0.13, (x, 0.18, z + 0.07), subdiv=3, col=col,
                         scale=(1.4, 0.8, 0.6))
            L.displace(b, strength=0.02, scale=0.05, seed=k)
            _m(b, M("bread"))
        planter("pl1", 4.1, -0.45, M, col, rng)
    elif p == "studio":
        # LED strip lines framing the glass + a slim bench
        bm = bmesh.new()
        L.bm_box(bm, (4.9, 0.03, 0.03), (-1.3, -0.02, 3.02))
        L.bm_box(bm, (4.9, 0.03, 0.03), (-1.3, -0.02, 0.52))
        L.bm_box(bm, (0.03, 0.03, 2.5), (-3.75, -0.02, 1.77))
        L.bm_box(bm, (0.03, 0.03, 2.5), (1.15, -0.02, 1.77))
        _m(L._obj_from_bm(bm, "led", col), M("led"))
        bm = bmesh.new()
        L.bm_box(bm, (1.8, 0.4, 0.08), (-1.3, -0.65, 0.45))
        L.bm_box(bm, (0.08, 0.4, 0.45), (-2.1, -0.65, 0.22))
        L.bm_box(bm, (0.08, 0.4, 0.45), (-0.5, -0.65, 0.22))
        _m(L._obj_from_bm(bm, "bench", col), M("frame"))
        planter("pl1", 4.2, -0.45, M, col, rng, r=0.3, h=0.7)
        planter("pl2", -4.4, -0.45, M, col, rng, r=0.3, h=0.7)

    # common: green city bin, bollards, leaves, gravel
    _m(L.cylinder("bin", 0.22, 0.85, (-4.7, -1.85, 0.57), radius2=0.24, col=col, segments=28),
       M("bin"))
    bm = bmesh.new()
    for x in (-1.0, 1.8, 4.6):
        L.bm_cyl(bm, 0.07, 0.8, (x, SIDEWALK + 0.4, 0.54), segments=14)
        L.bm_cyl(bm, 0.085, 0.06, (x, SIDEWALK + 0.4, 0.95), segments=14)
    _m(L._obj_from_bm(bm, "bollards", col, smooth=True), M("iron"))

    bm = bmesh.new()
    for _ in range(60):
        x = rng.uniform(-6, 6)
        on_walk = rng.random() < 0.5
        y = rng.uniform(SIDEWALK + 0.1, -0.2) if on_walk else rng.uniform(-6.5, SIDEWALK - 0.1)
        z = (CURB_H if on_walk else 0.0) + 0.003 + rng.random() * 0.004
        s = rng.uniform(0.03, 0.06)
        a = rng.uniform(0, math.tau)
        c, sn = math.cos(a), math.sin(a)
        pts = [(-s, -s * 0.55), (s, -s * 0.4), (s * 0.9, s * 0.55), (-s * 0.8, s * 0.45)]
        vs = [bm.verts.new((x + px * c - py * sn, y + px * sn + py * c, z)) for px, py in pts]
        bm.faces.new(vs)
    _m(L._obj_from_bm(bm, "leaves", col), M("leaf"))


# ---------------------------------------------------------------------------
# lights
# ---------------------------------------------------------------------------

def light_day(stage, col):
    L.world_day(strength=1.2 if stage > 1 else 1.35)
    L.add_light("SUN", "sun", (0, 0, 20), 2.4, color=kelvin_rgb(5600),
                rotation_deg=(48, 0, -32), size=3.0, col=col)


def light_night(cfg, V, bulb, col):
    L.world_night(strength=0.5)
    warm = kelvin_rgb(2600)
    L.add_light("SPOT", "lamp_spot", bulb, cfg["lamp_power"], color=warm, size=0.12,
                spot_deg=130, blend=0.7, col=col)
    L.add_light("POINT", "lamp_fill", bulb + Vector((0, 0, 0.1)), cfg["lamp_fill"], color=warm,
                size=0.15, col=col)
    if V.get("interior_k"):
        inner = kelvin_rgb(V["interior_k"])
    else:
        inner = _lin(V["interior_rgb"])[:3]
    # shop interior spill through the window and the door
    L.add_light("AREA", "shop_spill", (-1.3, 0.2, 1.75), V["interior_power"], color=inner,
                rotation_deg=(-90, 0, 0), size=4.4, size_y=2.2, col=col)
    L.add_light("AREA", "door_spill", (2.55, 0.2, 1.3), V["interior_power"] * 0.3, color=inner,
                rotation_deg=(-90, 0, 0), size=1.0, size_y=2.2, col=col)
    # neon sign glow onto the facade and pavement
    neon = _lin(V["neon"])[:3]
    L.add_light("AREA", "sign_glow", (0, -0.6, 3.6), 120, color=neon,
                rotation_deg=(-100, 0, 0), size=4.5, size_y=0.6, col=col)
    if V["props"] == "clinic":
        L.add_light("POINT", "cross_glow", (3.6, -0.75, 3.0), 60, color=neon, size=0.3, col=col)
    if V["props"] == "barber":
        L.add_light("POINT", "pole_glow", (1.65, -0.45, 2.0), 25, color=(1, 1, 1), size=0.2,
                    col=col)
    # warm upstairs windows
    for name, x, z in (("up_a", -3.6, 9.0), ("up_b", 1.2, 5.85), ("up_c", 3.6, 9.0)):
        L.add_light("AREA", name, (x, -0.1, z), 35, color=kelvin_rgb(3000),
                    rotation_deg=(-90, 0, 0), size=1.0, size_y=1.5, col=col)
    # cold moon / sky rim from behind-right
    L.add_light("SUN", "moon", (0, 0, 30), 0.07, color=kelvin_rgb(9000),
                rotation_deg=(25, 0, 160), size=1.5, col=col)
    # practical spill lights must not show up as glowing rectangles in camera
    for ob in col.objects:
        if ob.type == "LIGHT" and ob.data.type == "AREA":
            ob.visible_camera = False
    # far street light down the road for depth in the fog
    L.add_light("SPOT", "far_lamp", (-12.0, -3.0, 5.0), 260, color=kelvin_rgb(2300),
                size=0.2, spot_deg=110, blend=0.8, col=col)


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def build(stage, cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    V = VARIANTS[cfg["variant"]]
    rng = random.Random(42)
    M = Mats(stage, cfg, V)
    geo = L.collection("SHOP_geometry")
    fx = L.collection("SHOP_fx")
    lights = L.collection("SHOP_lights")

    build_ground(M, geo)
    build_buildings(M, geo, V, rng)
    build_shopfront(M, geo, V, rng)
    build_variant_props(M, geo, V, rng)
    bulb = street_lamp(M, geo)

    cam_cfg = V["camera"]
    cam = L.add_camera(cam_cfg["loc"], look_at=cam_cfg["at"], lens=cfg.get("lens", 18.0))

    if stage == 0:
        L.world_flat(hex_lin("#9cc9f2"), 1.0)
    elif stage <= 4:
        light_day(stage, lights)
    else:
        light_night(cfg, V, bulb, lights)

    if stage >= 6:
        L.fog_volume("fog", (-14, -9.0, 0.0), (14, 0.0, 12.0), density=cfg["fog_density"],
                     anisotropy=0.5, color=(0.7, 0.78, 0.95, 1), col=fx)

    if stage in (0, 7):
        rm = L.rain_material(stage)
        cl = cam_cfg["loc"]
        L.rain_streaks("rain", cl, count=cfg["rain_count"] if stage == 7 else 700,
                       x_range=(-6, 6), y_range=(cl[1] + 1.6, 0.0), z_range=(0, 9),
                       width=(0.006, 0.013) if stage == 7 else (0.02, 0.035),
                       length=(0.25, 0.55) if stage == 7 else (0.5, 1.0), col=fx, mat=rm)
        if stage == 7:
            L.rain_splashes("splash", count=cfg["splash_count"], x_range=(-5, 5),
                            y_range=(cl[1] + 2.4, SIDEWALK - 0.2), col=fx, mat=rm)

    exposure = {0: 0.0, 1: 0.3, 2: 0.8, 3: 0.8, 4: 0.75, 5: 0.75, 6: 0.55, 7: 0.55}[stage]
    return dict(camera=cam, exposure=exposure, bulb=bulb)
