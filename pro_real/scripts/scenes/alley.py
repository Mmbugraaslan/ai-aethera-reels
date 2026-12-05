"""
PRO_REAL scene: rainy night back-alley (the reference video scene).

Everything is procedural — 0 downloaded models, 0 image textures.
`build(stage, cfg)` rebuilds the full scene for one layer (0..7).
Geometry is identical for every stage (fixed seeds); only materials,
lights, atmosphere and rain change — that is what makes the step-by-step
comparison read as ONE shot getting better.

Coordinate system: alley runs along +Y, walls at x = ±2.5, ground z = 0.
"""
import math
import random

from mathutils import Vector

import pro_real_lib as L
from pro_real_lib import hex_lin, kelvin_rgb

HALF = 2.5          # half alley width
END = 22.0          # where the alley walls end (cross street)
BACK_Y = 30.0       # facade of the building across the street

CAMERA = dict(location=(0.25, 0.0, 1.0), rotation_deg=(93.0, 0.0, 0.0), lens=22.0)

DEFAULTS = dict(
    lamp_kelvin=2700, lamp_power=4200.0, lamp_fill=420.0,
    window_blue=hex_lin("#2f5fff"), blue_power=2600.0,
    fog_density=0.024, rain_count=3600, splash_count=150,
)


# ---------------------------------------------------------------------------
# material specs (single source of truth for every stage)
# ---------------------------------------------------------------------------

def specs(cfg):
    warm = (*kelvin_rgb(3000), 1.0)
    bulb = (*kelvin_rgb(cfg["lamp_kelvin"]), 1.0)
    return {
        "brick_l1": dict(name="brick_l1", kind="brick", color=hex_lin("#6c3324"),
                         toy=hex_lin("#e2573a"), axes="YZ", wet=0.55, bump=0.6),
        "brick_l2": dict(name="brick_l2", kind="brick", color=hex_lin("#5a2a20"),
                         toy=hex_lin("#c9452e"), axes="YZ", wet=0.55, bump=0.6),
        "brick_r1": dict(name="brick_r1", kind="brick", color=hex_lin("#5d2c21"),
                         toy=hex_lin("#ff7b3a"), axes="YZ", wet=0.55, bump=0.6),
        "brick_r2": dict(name="brick_r2", kind="brick", color=hex_lin("#6f3a2b"),
                         toy=hex_lin("#2b2d3b"), axes="YZ", wet=0.55, bump=0.6),
        "brick_back": dict(name="brick_back", kind="brick", color=hex_lin("#a2604c"),
                           toy=hex_lin("#c9b45c"), axes="XZ", wet=0.3, bump=0.5),
        "brick_far": dict(name="brick_far", kind="brick", color=hex_lin("#4f3229"),
                          toy=hex_lin("#8a8f99"), axes="YZ", wet=0.3),
        "ground": dict(name="ground", kind="ground", color=hex_lin("#3a3a3b"),
                       toy=hex_lin("#8d96a0"), wet=0.75, puddles=True,
                       puddle_amount=0.5, puddle_scale=0.42, puddle_centre=2.5, bump=0.45,
                       edge_from=1.5, edge_to=2.5),
        "concrete": dict(name="concrete", kind="concrete", color=hex_lin("#7c766c"),
                         toy=hex_lin("#d8d2c4"), rough=0.85, wet=0.4, grime=0.5),
        "metal_galv": dict(name="metal_galv", kind="metal", color=hex_lin("#8e9298"),
                           toy=hex_lin("#a9b4bd"), metal=0.9, rough=0.42, rust=0.25,
                           wet=0.4),
        "metal_dark": dict(name="metal_dark", kind="metal", color=hex_lin("#1c1d1f"),
                           toy=hex_lin("#30333a"), metal=0.8, rough=0.5, rust=0.55,
                           wet=0.4),
        "metal_shade": dict(name="metal_shade", kind="metal", color=hex_lin("#22362b"),
                            toy=hex_lin("#2f6b4b"), metal=0.7, rough=0.35, rust=0.3),
        "bag": dict(name="bag", kind="plastic_bag", color=hex_lin("#060607"),
                    toy=hex_lin("#2a2a2c"), rough=0.25, wet=0.5, bump=0.25),
        "wood": dict(name="wood", kind="wood", color=hex_lin("#6d533a"),
                     toy=hex_lin("#d08c3c"), rough=0.85, wet=0.35, bump=0.3),
        "cardboard": dict(name="cardboard", kind="cardboard", color=hex_lin("#8d6c45"),
                          toy=hex_lin("#e0a85a"), rough=0.9, wet=0.3),
        "paint": dict(name="paint", kind="paint", color=hex_lin("#b8b3a8"),
                      toy=hex_lin("#f2f0e8"), rough=0.5, wet=0.35),
        "paint_door": dict(name="paint_door", kind="paint", color=hex_lin("#26352c"),
                           toy=hex_lin("#3c8f5a"), rough=0.45, wet=0.35,
                           under=hex_lin("#5b4a3a")),
        "glass": dict(name="glass", kind="glass", color=hex_lin("#1f262f"),
                      toy=hex_lin("#5aa2ea"), rough=0.05),
        "glass_warm": dict(name="glass_warm", kind="glass", color=hex_lin("#232a33"),
                           toy=hex_lin("#5aa2ea"), rough=0.05,
                           emission=(warm, 7.0), day_curtain=hex_lin("#b88b4a")),
        "glass_blue": dict(name="glass_blue", kind="glass", color=hex_lin("#1f262f"),
                           toy=hex_lin("#5aa2ea"), rough=0.05,
                           emission=(cfg["window_blue"], 2.6)),
        "bulb": dict(name="bulb", kind="bulb", color=(0.9, 0.9, 0.85, 1),
                     toy=hex_lin("#fff3c4"), emission=(bulb, 80.0)),
        "leaf": dict(name="leaf", kind="leaf", color=hex_lin("#9b4a12"),
                     toy=hex_lin("#ffb03a"), wet=0.6),
        "stone": dict(name="stone", kind="plain", color=hex_lin("#8a847c"),
                      toy=hex_lin("#9a9a9a"), rough=0.5, wet=0.3, grime=0.2),
        "paper": dict(name="paper", kind="plain", color=hex_lin("#c9c3b5"),
                      toy=hex_lin("#ffffff"), rough=0.8, wet=0.7, grime=0.4),
        "wire": dict(name="wire", kind="plain", color=hex_lin("#0b0b0c"),
                     toy=hex_lin("#222222"), rough=0.4),
        "grate_hole": dict(name="grate_hole", kind="plain", color=(0.002, 0.002, 0.002, 1),
                           toy=hex_lin("#111111"), rough=0.9),
    }


class Mats:
    """Lazy material cache for the current stage."""

    def __init__(self, stage, cfg):
        self.stage = stage
        self.s = specs(cfg)
        self.cache = {}

    def __call__(self, key):
        if key not in self.cache:
            spec = dict(self.s[key])
            if key == "ground":
                self.cache[key] = L.make_ground_material(spec, self.stage)
            else:
                self.cache[key] = L.make_material(spec, self.stage)
        return self.cache[key]


def _mat(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)
    return ob


# ---------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------

def build_structure(M, col):
    # ground (covers alley + cross street)
    _mat(L.plane("ground", (16, 46), (0, 19, 0), col=col), M("ground"))

    # left buildings (two segments, different heights / set-backs)
    _mat(L.box("wall_L1", (1.0, 12.0, 13.0), (-HALF - 0.5, 3.0, 6.5), col=col), M("brick_l1"))
    _mat(L.box("wall_L2", (1.0, 13.0, 15.5), (-HALF - 0.65, 15.5, 7.75), col=col), M("brick_l2"))
    # right buildings
    _mat(L.box("wall_R1", (1.0, 14.0, 14.0), (HALF + 0.5, 4.0, 7.0), col=col), M("brick_r1"))
    _mat(L.box("wall_R2", (1.0, 11.0, 12.0), (HALF + 0.6, 16.5, 6.0), col=col), M("brick_r2"))

    # building across the street (lighter brick, grid of windows)
    _mat(L.box("back_bldg", (18.0, 6.0, 12.5), (0, BACK_Y + 3.0, 6.25), col=col), M("brick_back"))
    _mat(L.box("back_cornice", (18.4, 0.5, 0.45), (0, BACK_Y - 0.1, 12.3), col=col), M("concrete"))
    _mat(L.box("back_band", (18.2, 0.18, 0.22), (0, BACK_Y - 0.05, 3.6), col=col), M("concrete"))
    _mat(L.box("back_base", (18.2, 0.12, 0.6), (0, BACK_Y - 0.03, 0.3), col=col), M("concrete"))
    # far buildings along the cross street
    _mat(L.box("far_L", (2.0, 8.0, 11.0), (-9.0, 26.0, 5.5), col=col), M("brick_far"))
    _mat(L.box("far_R", (2.0, 8.0, 13.0), (9.0, 26.0, 6.5), col=col), M("brick_far"))

    # ledges / bands on the alley walls
    _mat(L.box("ledge_R1", (0.16, 14.0, 0.2), (HALF - 0.06, 4.0, 3.35), col=col), M("concrete"))
    _mat(L.box("ledge_L2", (0.14, 13.0, 0.18), (-HALF - 0.12, 15.5, 4.0), col=col), M("concrete"))
    _mat(L.box("cap_L1", (1.2, 12.0, 0.25), (-HALF - 0.5, 3.0, 13.1), col=col), M("concrete"))
    _mat(L.box("cap_R2", (1.2, 11.0, 0.25), (HALF + 0.6, 16.5, 12.1), col=col), M("concrete"))


def window(name, side, y, z, w, h, glass_key, M, col, wall_x=None):
    """Side-wall window: glass + frame + mullion + sill + lintel.
    side = -1 (left wall, faces +X) or +1 (right wall, faces -X)."""
    x0 = wall_x if wall_x is not None else side * HALF
    out = -side  # direction toward the alley
    t = 0.06
    gx = x0 + out * 0.01
    g = L.plane(f"{name}_glass", (h, w), (gx, y, z), rotation_deg=(0, 90, 0), col=col)
    _mat(g, M(glass_key))
    import bmesh
    bm = bmesh.new()
    fx = x0 + out * 0.04
    L.bm_box(bm, (0.08, w + 2 * t, t), (fx, y, z + h / 2 + t / 2))
    L.bm_box(bm, (0.08, w + 2 * t, t), (fx, y, z - h / 2 - t / 2))
    L.bm_box(bm, (0.08, t, h), (fx, y - w / 2 - t / 2, z))
    L.bm_box(bm, (0.08, t, h), (fx, y + w / 2 + t / 2, z))
    L.bm_box(bm, (0.06, 0.04, h), (fx, y, z))                 # mullion
    L.bm_box(bm, (0.06, w, 0.035), (fx, y, z + h * 0.18))     # transom
    fr = L._obj_from_bm(bm, f"{name}_frame", col)
    _mat(fr, M("paint"))
    bm = bmesh.new()
    L.bm_box(bm, (0.16, w + 0.25, 0.07), (x0 + out * 0.08, y, z - h / 2 - t - 0.035))
    L.bm_box(bm, (0.08, w + 0.3, 0.18), (x0 + out * 0.04, y, z + h / 2 + t + 0.09))
    sl = L._obj_from_bm(bm, f"{name}_sill", col)
    _mat(sl, M("concrete"))


def back_window(name, x, z, w, h, glass_key, M, col):
    y0 = BACK_Y - 0.01
    g = L.plane(f"{name}_glass", (w, h), (x, y0, z), rotation_deg=(90, 0, 0), col=col)
    _mat(g, M(glass_key))
    import bmesh
    bm = bmesh.new()
    t = 0.07
    fy = BACK_Y - 0.04
    L.bm_box(bm, (w + 2 * t, 0.08, t), (x, fy, z + h / 2 + t / 2))
    L.bm_box(bm, (w + 2 * t, 0.08, t), (x, fy, z - h / 2 - t / 2))
    L.bm_box(bm, (t, 0.08, h), (x - w / 2 - t / 2, fy, z))
    L.bm_box(bm, (t, 0.08, h), (x + w / 2 + t / 2, fy, z))
    L.bm_box(bm, (0.045, 0.06, h), (x, fy, z))
    L.bm_box(bm, (w, 0.06, 0.04), (x, fy, z + h * 0.15))
    _mat(L._obj_from_bm(bm, f"{name}_frame", col), M("paint"))
    bm = bmesh.new()
    L.bm_box(bm, (w + 0.3, 0.16, 0.08), (x, BACK_Y - 0.08, z - h / 2 - t - 0.04))
    L.bm_box(bm, (w + 0.35, 0.08, 0.2), (x, BACK_Y - 0.04, z + h / 2 + t + 0.1))
    _mat(L._obj_from_bm(bm, f"{name}_sill", col), M("concrete"))


def build_windows(M, col):
    # left wall
    for i, (y, z, key) in enumerate([(2.5, 7.4, "glass"), (2.5, 10.6, "glass"),
                                     (13.0, 7.6, "glass_warm"), (17.5, 7.6, "glass"),
                                     (13.0, 11.0, "glass"), (17.5, 11.0, "glass_warm")]):
        window(f"winL{i}", -1, y, z, 1.0, 1.55, key, M, col,
               wall_x=-HALF if y < 9 else -HALF - 0.15)
    # right wall — the big blue one near camera is the hero practical
    window("winR_blue", 1, 7.0, 4.7, 1.15, 1.7, "glass_blue", M, col)
    for i, (y, z, key) in enumerate([(3.4, 8.6, "glass"), (7.0, 8.4, "glass"),
                                     (15.5, 5.0, "glass"), (19.0, 5.0, "glass_warm"),
                                     (15.5, 8.4, "glass")]):
        window(f"winR{i}", 1, y, z, 1.0, 1.55, key, M, col,
               wall_x=HALF if y < 11 else HALF + 0.1)
    # back building grid (some lit at night)
    lit = {(1, 0), (2, 1), (0, 2), (3, 0)}
    for ci, x in enumerate([-3.9, -1.3, 1.3, 3.9]):
        for ri, z in enumerate([2.1, 5.3, 8.5]):
            key = "glass_warm" if (ci, ri) in lit else "glass"
            back_window(f"winB{ci}{ri}", x, z, 1.1, 1.65, key, M, col)


def build_fire_escape(M, col):
    import bmesh
    bm = bmesh.new()
    x_wall = HALF
    depth = 1.1
    y0, y1 = 9.6, 13.6
    xe = x_wall - depth
    for z in (3.8, 7.1, 10.4):
        # grating: frame + slats
        L.bm_box(bm, (depth, y1 - y0, 0.04), (x_wall - depth / 2, (y0 + y1) / 2, z))
        # rails
        for zz in (z + 0.5, z + 1.0):
            L.bm_box(bm, (0.035, y1 - y0, 0.035), (xe, (y0 + y1) / 2, zz))
        L.bm_box(bm, (depth, 0.035, 0.035), (x_wall - depth / 2, y0, z + 1.0))
        L.bm_box(bm, (depth, 0.035, 0.035), (x_wall - depth / 2, y1, z + 1.0))
        n = int((y1 - y0) / 0.14)
        for k in range(n + 1):
            yy = y0 + k * (y1 - y0) / n
            L.bm_box(bm, (0.016, 0.016, 1.0), (xe, yy, z + 0.5))
        # support brackets
        for yy in (y0 + 0.2, y1 - 0.2):
            L.bm_beam(bm, (x_wall, yy, z - 0.9), (xe + 0.05, yy, z - 0.02), 0.04)
    # stairs between platforms (stringers + treads)
    for z0, z1, flip in ((3.8, 7.1, False), (7.1, 10.4, True)):
        ya, yb = (y0 + 0.4, y1 - 0.6) if not flip else (y1 - 0.4, y0 + 0.6)
        for xo in (xe + 0.08, xe + 0.62):
            L.bm_beam(bm, (xo, ya, z0 + 0.02), (xo, yb, z1), 0.05)
        steps = 14
        for s in range(1, steps):
            t = s / steps
            L.bm_box(bm, (0.56, 0.2, 0.025),
                     (xe + 0.35, ya + (yb - ya) * t, z0 + (z1 - z0) * t))
    # drop ladder from first platform
    for xo in (xe + 0.1, xe + 0.5):
        L.bm_box(bm, (0.035, 0.035, 2.2), (xo, y0 + 0.5, 2.7))
    for k in range(8):
        L.bm_box(bm, (0.4, 0.025, 0.025), (xe + 0.3, y0 + 0.5, 1.75 + k * 0.28))
    _mat(L._obj_from_bm(bm, "fire_escape", col), M("metal_dark"))


def build_details(M, col, rng):
    import bmesh
    # drain pipes + brackets
    bm = bmesh.new()
    for x, y, h in ((-HALF + 0.08, 6.8, 13.0), (HALF - 0.08, 1.4, 14.0),
                    (HALF - 0.08 + 0.1, 14.2, 12.0), (-HALF - 0.07, 20.5, 15.5)):
        L.bm_cyl(bm, 0.055, h, (x, y, h / 2), segments=12)
        for k in range(int(h // 1.8)):
            L.bm_box(bm, (0.1, 0.13, 0.04), (x, y, 0.8 + k * 1.8))
        L.bm_cyl(bm, 0.06, 0.35, (x + (0.12 if x < 0 else -0.12), y, 0.15),
                 rot_deg=(0, 50 if x < 0 else -50, 0), segments=12)
    # conduit along left wall
    L.bm_cyl(bm, 0.022, 9.0, (-HALF + 0.05, 4.0, 3.15), rot_deg=(90, 0, 0), segments=8)
    _mat(L._obj_from_bm(bm, "pipes", col, smooth=True), M("metal_dark"))

    # electrical / meter boxes
    _mat(L.box("elec_L", (0.16, 0.5, 0.72), (-HALF + 0.08, 8.6, 2.3), col=col, bevel=0.01), M("paint"))
    _mat(L.box("elec_L2", (0.12, 0.3, 0.4), (-HALF + 0.06, 9.2, 2.1), col=col, bevel=0.01), M("metal_galv"))
    _mat(L.box("elec_R", (0.14, 0.45, 0.6), (HALF - 0.07, 9.0, 2.0), col=col, bevel=0.01), M("paint"))

    # AC units with dark grilles
    for i, (y, z) in enumerate(((4.6, 6.0), (17.6, 8.6), (5.2, 10.4))):
        x = HALF - 0.28
        _mat(L.box(f"ac{i}", (0.55, 0.85, 0.58), (x, y, z), col=col, bevel=0.015), M("paint"))
        _mat(L.box(f"ac{i}_grille", (0.02, 0.6, 0.42), (x - 0.28, y, z), col=col), M("metal_dark"))
        bm = bmesh.new()
        L.bm_box(bm, (0.5, 0.04, 0.04), (x + 0.02, y - 0.35, z - 0.33))
        L.bm_box(bm, (0.5, 0.04, 0.04), (x + 0.02, y + 0.35, z - 0.33))
        _mat(L._obj_from_bm(bm, f"ac{i}_bracket", col), M("metal_dark"))

    # door on the left (deep green, frame, step)
    _mat(L.box("door", (0.06, 1.05, 2.15), (-HALF - 0.12, 11.2, 1.1), col=col, bevel=0.005), M("paint_door"))
    bm = bmesh.new()
    L.bm_box(bm, (0.1, 1.25, 0.1), (-HALF - 0.1, 11.2, 2.25))
    L.bm_box(bm, (0.1, 0.1, 2.2), (-HALF - 0.1, 10.62, 1.1))
    L.bm_box(bm, (0.1, 0.1, 2.2), (-HALF - 0.1, 11.78, 1.1))
    _mat(L._obj_from_bm(bm, "door_frame", col), M("metal_dark"))
    _mat(L.box("door_step", (0.35, 1.3, 0.14), (-HALF + 0.05, 11.2, 0.07), col=col, bevel=0.01), M("concrete"))

    # overhead wires (catenaries) + one along the wall
    for i, (p0, p1, sag) in enumerate((((-HALF, 6.5, 9.6), (HALF, 8.2, 10.3), 0.55),
                                       ((-HALF, 7.0, 9.9), (HALF, 8.6, 10.6), 0.6),
                                       ((-HALF, 12.5, 11.2), (HALF, 11.2, 10.4), 0.5),
                                       ((-HALF, 16.0, 8.6), (HALF, 18.2, 9.4), 0.45),
                                       ((-HALF + 0.05, 1.0, 8.2), (-HALF + 0.05, 9.0, 8.0), 0.25))):
        L.catenary_wire(f"wire{i}", p0, p1, sag=sag, radius=0.009, col=col, mat=M("wire"))


def build_lamp(M, col):
    """Wall-mounted industrial lamp on the left wall. Returns bulb position."""
    import bmesh
    y = 7.6
    x_wall = -HALF
    bm = bmesh.new()
    L.bm_box(bm, (0.06, 0.18, 0.3), (x_wall + 0.03, y, 4.95))               # wall plate
    L.bm_cyl(bm, 0.025, 0.85, (x_wall + 0.45, y, 5.05), rot_deg=(0, 90, 0))  # arm
    L.bm_beam(bm, (x_wall + 0.05, y, 4.75), (x_wall + 0.45, y, 5.05), 0.025)  # brace
    L.bm_cyl(bm, 0.02, 0.18, (x_wall + 0.86, y, 4.96))                       # drop
    _mat(L._obj_from_bm(bm, "lamp_arm", col, smooth=True), M("metal_dark"))
    shade = L.cylinder("lamp_shade", 0.06, 0.2, (x_wall + 0.86, y, 4.8),
                       radius2=0.3, col=col, cap=False, segments=32)
    # radius1 is bottom in create_cone -> flip so the wide end points down
    shade.rotation_euler = (math.pi, 0, 0)
    _mat(shade, M("metal_shade"))
    bulb_pos = Vector((x_wall + 0.86, y, 4.78))
    _mat(L.sphere("lamp_bulb", 0.065, bulb_pos, col=col), M("bulb"))
    return bulb_pos


def build_props(M, col, rng):
    import bmesh
    # trash cans
    for i, (x, y, tilt) in enumerate(((-1.95, 5.6, 0), (-1.55, 6.35, 12))):
        _mat(L.cylinder(f"can{i}", 0.27, 0.74, (x, y, 0.37), radius2=0.3, col=col,
                        segments=40), M("metal_galv"))
        for zz in (0.2, 0.5):
            _mat(L.cylinder(f"can{i}_rib{zz}", 0.285 + zz * 0.03, 0.03, (x, y, zz),
                            col=col, segments=40), M("metal_galv"))
        lid = L.cylinder(f"can{i}_lid", 0.32, 0.05, (x, y, 0.77), radius2=0.2,
                         col=col, segments=40)
        if tilt:
            lid.location = (x + 0.12, y - 0.05, 0.8)
            lid.rotation_euler = (math.radians(tilt), math.radians(-8), 0)
        _mat(lid, M("metal_galv"))
        _mat(L.cylinder(f"can{i}_handle", 0.035, 0.04, lid.location + Vector((0, 0, 0.04)),
                        col=col), M("metal_galv"))

    # garbage bags (displaced spheres)
    bag_spots = [(-2.0, 4.85, 0.36), (-1.45, 5.15, 0.3), (-2.05, 7.1, 0.33),
                 (-1.2, 5.9, 0.26), (1.85, 8.6, 0.34), (2.05, 9.2, 0.28), (1.6, 9.0, 0.24)]
    for i, (x, y, r) in enumerate(bag_spots):
        b = L.sphere(f"bag{i}", r, (x, y, r * 0.62), subdiv=4, col=col,
                     scale=(1.0, rng.uniform(0.8, 1.1), 0.78))
        b.rotation_euler = (0, 0, rng.uniform(0, math.pi))
        L.displace(b, strength=r * 0.28, scale=0.12 + rng.random() * 0.05)
        _mat(b, M("bag"))
        knot = L.sphere(f"bag{i}_knot", r * 0.16, (x + 0.03, y, r * 1.25), subdiv=2,
                        col=col, scale=(1, 1, 1.6))
        _mat(knot, M("bag"))

    # wooden pallets leaning on the right wall
    for i, (y, ang) in enumerate(((7.1, 18), (7.45, 14))):
        bm = bmesh.new()
        for k in range(6):                       # deck boards
            L.bm_box(bm, (0.1, 1.2, 0.022), (-0.45 + k * 0.18, 0, 0.133))
        for k in range(3):                       # stringers
            L.bm_box(bm, (0.1, 1.2, 0.09), (-0.45 + k * 0.45, 0, 0.078))
        for k in range(3):                       # bottom boards
            L.bm_box(bm, (1.0, 0.1, 0.022), (0, -0.55 + k * 0.55, 0.011))
        p = L._obj_from_bm(bm, f"pallet{i}", col)
        # lean angle from vertical = ang: face normal points to the alley
        p.rotation_euler = (0, math.radians(-90 + ang), 0)
        p.location = (HALF - 0.22 - i * 0.07, y, 0.5)
        _mat(p, M("wood"))

    # cardboard boxes
    _mat(L.box("box0", (0.5, 0.42, 0.36), (1.85, 6.35, 0.18), (0, 0, 17), col=col, bevel=0.008), M("cardboard"))
    _mat(L.box("box1", (0.42, 0.34, 0.3), (1.8, 6.4, 0.51), (0, 0, -9), col=col, bevel=0.008), M("cardboard"))
    _mat(L.box("box_flat", (0.7, 0.55, 0.025), (1.3, 5.6, 0.013), (0, 0, 33), col=col), M("cardboard"))

    # drain grate near camera
    bm = bmesh.new()
    gx, gy = 0.45, 2.3
    L.bm_box(bm, (0.62, 0.46, 0.02), (gx, gy, 0.0))
    _mat(L._obj_from_bm(bm, "grate_hole", col), M("grate_hole"))
    bm = bmesh.new()
    L.bm_box(bm, (0.66, 0.04, 0.03), (gx, gy - 0.23, 0.012))
    L.bm_box(bm, (0.66, 0.04, 0.03), (gx, gy + 0.23, 0.012))
    L.bm_box(bm, (0.04, 0.5, 0.03), (gx - 0.33, gy, 0.012))
    L.bm_box(bm, (0.04, 0.5, 0.03), (gx + 0.33, gy, 0.012))
    for k in range(11):
        L.bm_box(bm, (0.022, 0.44, 0.025), (gx - 0.27 + k * 0.054, gy, 0.01))
    _mat(L._obj_from_bm(bm, "grate", col), M("metal_dark"))

    # leaves (one mesh, colour per island)
    bm = bmesh.new()
    for _ in range(260):
        near_wall = rng.random() < 0.55
        x = (rng.choice((-1, 1)) * rng.uniform(1.4, 2.45)) if near_wall else rng.uniform(-1.6, 1.8)
        y = 0.5 + (16.0 * rng.random() ** 1.4)
        s = rng.uniform(0.035, 0.07)
        a = rng.uniform(0, math.tau)
        c, sn = math.cos(a), math.sin(a)
        pts = [(-s, -s * 0.55), (s, -s * 0.4), (s * 0.9, s * 0.55), (-s * 0.8, s * 0.45)]
        vs = [bm.verts.new((x + px * c - py * sn, y + px * sn + py * c,
                            0.002 + rng.random() * 0.006)) for px, py in pts]
        bm.faces.new(vs)
    _mat(L._obj_from_bm(bm, "leaves", col), M("leaf"))

    # foreground gravel / debris
    bm = bmesh.new()
    for _ in range(180):
        x = rng.uniform(-1.4, 1.9)
        y = 0.55 + 3.8 * rng.random() ** 1.5
        r = rng.uniform(0.006, 0.022)
        d = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        bmesh.ops.scale(bm, vec=Vector((1, rng.uniform(0.7, 1.2), 0.55)), verts=d["verts"])
        bmesh.ops.translate(bm, vec=Vector((x, y, r * 0.3)), verts=d["verts"])
    _mat(L._obj_from_bm(bm, "gravel", col, smooth=True), M("stone"))

    # paper scraps
    bm = bmesh.new()
    for _ in range(14):
        x, y = rng.uniform(-2.2, 2.2), rng.uniform(1.0, 14.0)
        w, h = rng.uniform(0.06, 0.15), rng.uniform(0.04, 0.1)
        a = rng.uniform(0, math.tau)
        c, sn = math.cos(a), math.sin(a)
        vs = [bm.verts.new((x + px * c - py * sn, y + px * sn + py * c, 0.004))
              for px, py in ((-w, -h), (w, -h), (w, h), (-w, h))]
        bm.faces.new(vs)
    _mat(L._obj_from_bm(bm, "paper", col), M("paper"))


# ---------------------------------------------------------------------------
# lighting per stage
# ---------------------------------------------------------------------------

def light_day(stage, col):
    L.world_day(strength=1.25 if stage > 1 else 1.4)
    L.add_light("SUN", "sun", (0, 0, 20), 2.6, color=kelvin_rgb(5600),
                rotation_deg=(38, 0, 28), size=3.0, col=col)


def light_night(cfg, bulb_pos, col):
    L.world_night(strength=0.55)
    warm = kelvin_rgb(cfg["lamp_kelvin"])
    # the street lamp: wide spot down + small point for wall/shade glow
    L.add_light("SPOT", "lamp_spot", bulb_pos + Vector((0, 0, -0.02)), cfg["lamp_power"],
                color=warm, rotation_deg=(0, 0, 0), size=0.06, spot_deg=125, blend=0.6,
                col=col)
    L.add_light("POINT", "lamp_fill", bulb_pos + Vector((0, 0, 0.05)), cfg["lamp_fill"],
                color=warm, size=0.08, col=col)
    # blue window spill (area light just inside the glass, facing the alley)
    L.add_light("AREA", "window_blue", (HALF + 0.05, 7.0, 4.7), cfg["blue_power"],
                color=cfg["window_blue"][:3], rotation_deg=(0, 90, 0), size=1.1,
                size_y=1.6, col=col)
    # warm practicals in other lit windows (subtle)
    for name, loc, rot in (("win_warm_L", (-HALF - 0.1, 13.0, 7.6), (0, -90, 0)),
                           ("win_warm_R", (HALF + 0.15, 19.0, 5.0), (0, 90, 0))):
        L.add_light("AREA", name, loc, 70, color=kelvin_rgb(3000), rotation_deg=rot,
                    size=1.0, size_y=1.5, col=col)
    # distant street light at the cross street — gives depth glow in fog
    L.add_light("SPOT", "cross_street", (-3.8, 26.0, 6.5), 900, color=kelvin_rgb(2400),
                rotation_deg=(0, 0, 0), size=0.2, spot_deg=110, blend=0.8, col=col)
    # faint cold moonlight from above to separate silhouettes
    L.add_light("SUN", "moon", (0, 0, 30), 0.06, color=kelvin_rgb(9000),
                rotation_deg=(20, 0, -30), size=1.5, col=col)


# ---------------------------------------------------------------------------
# entry point
# ---------------------------------------------------------------------------

def build(stage, cfg=None):
    cfg = {**DEFAULTS, **(cfg or {})}
    rng = random.Random(42)
    M = Mats(stage, cfg)
    col_geo = L.collection("ALLEY_geometry")
    col_fx = L.collection("ALLEY_fx")
    col_lights = L.collection("ALLEY_lights")

    build_structure(M, col_geo)
    build_windows(M, col_geo)
    build_fire_escape(M, col_geo)
    build_details(M, col_geo, rng)
    bulb = build_lamp(M, col_geo)
    build_props(M, col_geo, rng)

    cam = L.add_camera(CAMERA["location"], rotation_deg=CAMERA["rotation_deg"],
                       lens=CAMERA["lens"])

    if stage == 0:
        L.world_flat(hex_lin("#9cc9f2"), 1.0)
    elif stage <= 4:
        light_day(stage, col_lights)
    else:
        light_night(cfg, bulb, col_lights)

    if stage >= 6:
        L.fog_volume("fog", (-HALF + 0.02, 0.4, 0.0), (HALF - 0.02, BACK_Y - 0.2, 14.0),
                     density=cfg["fog_density"], anisotropy=0.45,
                     color=(0.74, 0.8, 0.94, 1), col=col_fx)
        # thinner fog over the cross street
        L.fog_volume("fog_street", (-12, END + 0.05, 0.0), (12, BACK_Y - 0.2, 12.0),
                     density=cfg["fog_density"] * 0.7, anisotropy=0.45,
                     color=(0.74, 0.8, 0.94, 1), col=col_fx)

    if stage in (0, 7):
        rm = L.rain_material(stage)
        L.rain_streaks("rain", CAMERA["location"], count=cfg["rain_count"] if stage == 7 else 900,
                       width=(0.006, 0.014) if stage == 7 else (0.02, 0.035),
                       length=(0.25, 0.6) if stage == 7 else (0.5, 1.1),
                       col=col_fx, mat=rm)
        if stage == 7:
            L.rain_splashes("splashes", count=cfg["splash_count"], col=col_fx, mat=rm)

    # exposure tuned per mood (AgX)
    exposure = {0: 0.0, 1: 0.3, 2: 0.9, 3: 0.9, 4: 0.85, 5: 0.7, 6: 0.45, 7: 0.45}[stage]
    return dict(camera=cam, exposure=exposure, bulb=bulb)
